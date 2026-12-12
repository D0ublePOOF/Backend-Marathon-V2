const FOLIO_HEADER = 'folio';
const coordinate = /^(0|[1-9][0-9]*)$/;
const hexBytes = /^(?:[a-f0-9]{2})+$/;

function number(value) {
  const num = Number(value);
  if (!coordinate.test(value) || !Number.isSafeInteger(num)) throw new Error('Invalid native coordinate');
  return num;
}

function byteBoundaryTable(text) {
  let cursor = 0;
  const boundaries = [cursor];
  for (const scalar of text) {
    cursor += Buffer.byteLength(scalar, 'utf8');
    boundaries.push(cursor);
  }
  return boundaries;
}

function decodeNativeOutput(output, text, revision, dialect) {
  const [header, ...lines] = output.trimEnd().split(/\r?\n/);
  const [magic, actualRevision, mode, length, count, ...rest] = header.split('\t');
  const bytes = Buffer.from(text, 'utf8');
  if (rest.length || magic !== FOLIO_HEADER || mode !== dialect || number(actualRevision) !== revision
      || number(length) !== bytes.length || number(count) !== lines.length) {
    throw new Error('Response belongs to a different edition or dialect');
  }
  const boundaries = dialect === 'scalar' ? byteBoundaryTable(text) : null;
  let previous = 0;
  return lines.map(line => {
    const [hex, startText, endText, ...extra] = line.split('\t');
    if (extra.length || !hexBytes.test(hex)) throw new Error('Invalid native term');
    const startPoint = number(startText), endPoint = number(endText);
    const start = boundaries ? boundaries[startPoint] : startPoint;
    const end = boundaries ? boundaries[endPoint] : endPoint;
    if (start === undefined || end === undefined || start < previous || end <= start || end > bytes.length
        || (bytes[start] & 192) === 128 || (bytes[end] & 192) === 128) {
      throw new Error('Native term boundaries do not match the edition');
    }
    const word = Buffer.from(hex, 'hex').toString('utf8');
    const match = bytes.subarray(start, end).toString('utf8').replace(/[A-Z]/g, c => c.toLowerCase());
    if (word !== match) throw new Error('Native term differs from the document');
    previous = end;
    return { word, start, end };
  });
}

module.exports = { decodeNativeOutput };
