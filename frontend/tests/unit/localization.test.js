import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';


function flatten(value, prefix = '') {
  return Object.entries(value).flatMap(([key, item]) => {
    const next = prefix ? `${prefix}.${key}` : key;
    return item && typeof item === 'object' ? flatten(item, next) : [next];
  });
}

describe('localization catalogs', () => {
  it('keeps German and English keys in parity', () => {
    const root = path.resolve('src/i18n');
    const de = JSON.parse(fs.readFileSync(path.join(root, 'de.json'), 'utf8'));
    const en = JSON.parse(fs.readFileSync(path.join(root, 'en.json'), 'utf8'));
    expect(flatten(de).sort()).toEqual(flatten(en).sort());
  });
});
