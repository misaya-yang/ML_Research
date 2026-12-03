const MAX_BYTES = 2 * 1024 * 1024;
const HEX_256 = /^[a-f0-9]{64}$/;
const RECEIPT_NAME = /^(?:w1-[a-f0-9]{64}-[a-f0-9]{32}-[0-9]{1,12}-|drive-sync-test-)([a-f0-9]{64})\.json$/;

function doPost(event) {
  const body = event && event.postData && event.postData.contents;
  if (typeof body !== 'string' || body.length > 4 * Math.ceil(MAX_BYTES / 3) + 512) {
    return reply_({ok: false, error: 'invalid_request'});
  }

  let request;
  try {
    request = JSON.parse(body);
  } catch (error) {
    return reply_({ok: false, error: 'invalid_request'});
  }
  const name = request && typeof request.name === 'string' && RECEIPT_NAME.exec(request.name);
  if (!name || name[0] !== request.name || typeof request.data !== 'string' ||
      typeof request.signature !== 'string' || request.signature.length !== 64 || !HEX_256.test(request.signature)) {
    return reply_({ok: false, error: 'invalid_request'});
  }

  const properties = PropertiesService.getScriptProperties();
  const key = properties.getProperty('UPLOAD_KEY') || '';
  const folderId = properties.getProperty('DRIVE_FOLDER_ID');
  if (key.length !== 64 || !HEX_256.test(key) || !folderId) {
    return reply_({ok: false, error: 'setup_missing'});
  }
  // The signed filename commits to the receipt identity and the hash of its bytes.
  const expected = hex_(Utilities.computeHmacSha256Signature(request.name, key, Utilities.Charset.US_ASCII));
  let differences = 0;
  for (let i = 0; i < expected.length; i++) {
    differences |= expected.charCodeAt(i) ^ request.signature.charCodeAt(i);
  }
  if (differences !== 0) {
    return reply_({ok: false, error: 'signature_mismatch'});
  }

  let bytes;
  try {
    bytes = Utilities.base64Decode(request.data);
  } catch (error) {
    return reply_({ok: false, error: 'invalid_data'});
  }
  const digest = name[1];
  if (bytes.length > MAX_BYTES || sha256_(bytes) !== digest) {
    return reply_({ok: false, error: 'hash_or_size_mismatch'});
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) {
    return reply_({ok: false, error: 'busy'});
  }
  try {
    const folder = DriveApp.getFolderById(folderId);
    const existing = folder.getFilesByName(request.name);
    const duplicate = existing.hasNext();
    if (duplicate) {
      if (sha256_(existing.next().getBlob().getBytes()) !== digest) {
        return reply_({ok: false, error: 'drive_name_conflict'});
      }
    } else {
      folder.createFile(Utilities.newBlob(bytes, 'application/json', request.name));
    }
    return reply_({ok: true, sha256: digest, duplicate: duplicate});
  } catch (error) {
    return reply_({ok: false, error: 'drive_write_failed'});
  } finally {
    lock.releaseLock();
  }
}

function sha256_(bytes) {
  return hex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, bytes));
}

function hex_(bytes) {
  return Array.from(bytes, byte => (byte & 0xff).toString(16).padStart(2, '0')).join('');
}

function reply_(result) {
  return ContentService.createTextOutput(JSON.stringify(result)).setMimeType(ContentService.MimeType.JSON);
}
