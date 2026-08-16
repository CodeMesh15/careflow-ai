'''API endpoints for Task 1: voice nursing documentation.'''

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from config import settings
from security import require_roles
from services.voice_documentation import structure_with_openai

router = APIRouter(
    prefix='/api/voice',
    tags=['voice documentation'],
    dependencies=[Depends(require_roles('nurse', 'reviewer', 'admin'))],
)
SUPPORTED_AUDIO_TYPES = {
    'audio/webm', 'audio/wav', 'audio/x-wav', 'audio/mpeg', 'audio/mp4',
    'audio/ogg', 'audio/flac', 'video/webm',
}
MAX_AUDIO_BYTES = 20 * 1024 * 1024


class StructureRequest(BaseModel):
    transcript: str = Field(min_length=3, max_length=12_000)
    resident_reference: str | None = Field(default=None, max_length=100)
    documented_at: datetime | None = None
    category: Literal[
        'general', 'wound', 'medication', 'mobility', 'nutrition', 'vitals', 'incident'
    ] = 'general'
    locale: Literal['de', 'en'] = 'de'


class StructuredDocument(BaseModel):
    id: str
    resident_reference: str | None
    documented_at: datetime
    category: str
    title: str
    observation: str
    actions: str
    response: str
    follow_up: str
    risk_flags: list[str]
    source_transcript: str
    confidence: float = Field(ge=0, le=1)
    engine: str
    status: Literal['draft'] = 'draft'
    human_review_required: Literal[True] = True


@router.get('/capabilities')
async def capabilities():
    return {
        'transcription': 'openai' if settings.OPENAI_API_KEY else 'browser-or-manual',
        'structuring': 'openai-with-local-fallback' if settings.OPENAI_API_KEY else 'local-rules',
        'max_audio_mb': MAX_AUDIO_BYTES // (1024 * 1024),
        'supported_locales': ['de', 'en'],
    }


@router.post('/transcribe')
async def transcribe_audio(audio: UploadFile = File(...), language: str = 'de'):
    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail='Server transcription is not configured. Use live browser dictation or enter text manually.',
        )
    if audio.content_type not in SUPPORTED_AUDIO_TYPES:
        raise HTTPException(status_code=415, detail='Unsupported audio format.')

    content = await audio.read(MAX_AUDIO_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail='The audio recording is empty.')
    if len(content) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail='Audio files are limited to 20 MB.')

    from openai import AsyncOpenAI

    try:
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        result = await client.audio.transcriptions.create(
            model=settings.OPENAI_TRANSCRIPTION_MODEL,
            file=(audio.filename or 'recording.webm', content, audio.content_type),
            language='de' if language.startswith('de') else 'en',
        )
        return {'transcript': result.text.strip(), 'engine': 'openai'}
    except Exception as exc:
        raise HTTPException(status_code=502, detail='Transcription service is temporarily unavailable.') from exc


@router.post('/structure', response_model=StructuredDocument)
async def structure_voice_notes(request: StructureRequest):
    transcript = ' '.join(request.transcript.split())
    result = await structure_with_openai(
        transcript=transcript,
        category=request.category,
        locale=request.locale,
        api_key=settings.OPENAI_API_KEY,
        model=settings.OPENAI_STRUCTURING_MODEL,
    )
    documented_at = request.documented_at or datetime.now(timezone.utc)
    if documented_at.tzinfo is None:
        documented_at = documented_at.replace(tzinfo=timezone.utc)

    return StructuredDocument(
        id=str(uuid4()),
        resident_reference=request.resident_reference,
        documented_at=documented_at,
        category=request.category,
        title=result.title,
        observation=result.observation,
        actions=result.actions,
        response=result.response,
        follow_up=result.follow_up,
        risk_flags=result.risk_flags,
        source_transcript=transcript,
        confidence=result.confidence,
        engine=result.engine,
    )
