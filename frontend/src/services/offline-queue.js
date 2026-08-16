const DB_NAME = 'careflow-offline';
const DB_VERSION = 1;
const DRAFT_STORE = 'drafts';
const KEY_STORE = 'keys';
const encoder = new TextEncoder();
const decoder = new TextDecoder();

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(DRAFT_STORE)) db.createObjectStore(DRAFT_STORE, { keyPath: 'id' });
      if (!db.objectStoreNames.contains(KEY_STORE)) db.createObjectStore(KEY_STORE, { keyPath: 'id' });
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

function requestResult(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function encryptionKey(db) {
  const readTransaction = db.transaction(KEY_STORE, 'readonly');
  const existing = await requestResult(readTransaction.objectStore(KEY_STORE).get('draft-key'));
  if (existing?.key) return existing.key;
  const key = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
  const writeTransaction = db.transaction(KEY_STORE, 'readwrite');
  await requestResult(writeTransaction.objectStore(KEY_STORE).put({ id: 'draft-key', key }));
  return key;
}

function encodeBase64(value) {
  return btoa(String.fromCharCode(...new Uint8Array(value)));
}

function decodeBase64(value) {
  return Uint8Array.from(atob(value), (character) => character.charCodeAt(0));
}

async function encryptPayload(key, id, payload) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ciphertext = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv, additionalData: encoder.encode(id) },
    key,
    encoder.encode(JSON.stringify(payload)),
  );
  return { iv: encodeBase64(iv), ciphertext: encodeBase64(ciphertext) };
}

async function decryptPayload(key, row) {
  const plaintext = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: decodeBase64(row.iv), additionalData: encoder.encode(row.id) },
    key,
    decodeBase64(row.ciphertext),
  );
  return JSON.parse(decoder.decode(plaintext));
}

export async function saveOfflineDraft(payload) {
  const db = await openDatabase();
  try {
    const key = await encryptionKey(db);
    const id = crypto.randomUUID();
    const encrypted = await encryptPayload(key, id, payload);
    const transaction = db.transaction(DRAFT_STORE, 'readwrite');
    await requestResult(transaction.objectStore(DRAFT_STORE).put({
      id, ...encrypted, baseVersion: 0, createdAt: new Date().toISOString(),
    }));
    return id;
  } finally {
    db.close();
  }
}

export async function listOfflineDrafts() {
  const db = await openDatabase();
  try {
    const key = await encryptionKey(db);
    const transaction = db.transaction(DRAFT_STORE, 'readonly');
    const rows = await requestResult(transaction.objectStore(DRAFT_STORE).getAll());
    return Promise.all(rows.map(async (row) => ({
      id: row.id, baseVersion: row.baseVersion, createdAt: row.createdAt,
      payload: await decryptPayload(key, row),
    })));
  } finally {
    db.close();
  }
}

async function deleteDraft(id) {
  const db = await openDatabase();
  try {
    const transaction = db.transaction(DRAFT_STORE, 'readwrite');
    await requestResult(transaction.objectStore(DRAFT_STORE).delete(id));
  } finally {
    db.close();
  }
}

function deviceId() {
  let value = localStorage.getItem('careflow_device_id');
  if (!value) {
    value = `device-${crypto.randomUUID()}`;
    localStorage.setItem('careflow_device_id', value);
  }
  return value;
}

export async function syncOfflineDrafts(api) {
  if (!navigator.onLine) return { synced: 0, pending: (await listOfflineDrafts()).length };
  const drafts = await listOfflineDrafts();
  let synced = 0;
  for (const draft of drafts) {
    try {
      const receipt = await api.syncOfflineDraft({
        client_id: draft.id,
        device_id: deviceId(),
        base_version: draft.baseVersion,
        payload: draft.payload,
      });
      if (receipt.delete_local === true && receipt.client_id === draft.id) {
        await deleteDraft(draft.id);
        synced += 1;
      }
    } catch (_) {
      // Keep encrypted ciphertext for explicit retry or conflict resolution.
    }
  }
  return { synced, pending: drafts.length - synced };
}

export async function offlineDraftCount() {
  const db = await openDatabase();
  try {
    const transaction = db.transaction(DRAFT_STORE, 'readonly');
    return await requestResult(transaction.objectStore(DRAFT_STORE).count());
  } finally {
    db.close();
  }
}
