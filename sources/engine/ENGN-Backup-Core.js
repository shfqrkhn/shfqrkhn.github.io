(function (root) {
  'use strict';
  const encoder = new TextEncoder();
  const utf8Bytes = text => encoder.encode(text).length;
  function prepare(text, limitBytes, validate, revision) {
    const bytes = utf8Bytes(text);
    if (bytes > limitBytes) throw RangeError('Backup exceeds import limit');
    const value = JSON.parse(text);
    if (!validate(value)) throw TypeError('Invalid backup');
    return {value, bytes, revision};
  }
  async function commitPrepared(preview, adapter) {
    return adapter.lock(async () => {
      if (await adapter.revision() !== preview.revision) return 'stale';
      await adapter.snapshot();
      try {
        await adapter.apply(preview.value);
        await adapter.finish();
        return 'saved';
      } catch (error) {
        await adapter.rollback();
        throw error;
      }
    });
  }
  function recoverPreferences(store, journalKey, allowedKeys) {
    const raw = store.getItem(journalKey);
    if (raw === null) return false;
    const pending = JSON.parse(raw);
    if (!Array.isArray(pending) || pending.some(row => !Array.isArray(row) ||
        row.length !== 2 || !allowedKeys.includes(row[0]) ||
        (row[1] !== null && typeof row[1] !== 'string'))) throw TypeError('Invalid restore journal');
    // Put back every key that changed, even when one refuses; the journal stays until all are back.
    let failure = null;
    for (const [key, oldValue] of pending) {
      try {
        if (store.getItem(key) === oldValue) continue;
        if (oldValue === null) store.removeItem(key);
        else store.setItem(key, oldValue);
      } catch (error) { failure = error; }
    }
    if (failure) throw failure;
    store.removeItem(journalKey);
    return true;
  }

  function replacePreferences(store, journalKey, keys, plan, expectedSnapshot) {
    if (store.getItem(journalKey) !== null) return 'recovery';
    const snapshot = keys.map(key => [key, store.getItem(key)]);
    if (JSON.stringify(snapshot) !== expectedSnapshot) return 'stale';
    const written = new Set(plan.map(([key]) => key));
    if (written.size !== plan.length || plan.some(([key,value]) =>
        !keys.includes(key) || typeof value !== 'string')) throw TypeError('Invalid preference writes');
    store.setItem(journalKey, JSON.stringify(snapshot.filter(([key]) => written.has(key))));
    try {
      for (const [key,value] of plan) store.setItem(key, value);
      store.removeItem(journalKey);
    } catch (error) {
      try { recoverPreferences(store, journalKey, keys); }
      catch (_) { return 'recovery'; }
      throw error;
    }
    return 'saved';
  }

  const api = {utf8Bytes, prepare, commitPrepared, recoverPreferences, replacePreferences};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.OmnBackup = api;
})(globalThis);
