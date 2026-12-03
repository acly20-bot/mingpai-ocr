// Conservative serial-only supplement policy. It never changes a record itself.
export function extractSupplementSerials(raw) {
  const src = String(raw ?? '').normalize('NFKC').replace(/[‐‑‒–—−]/g, '-');
  const rows = src.split(/\r\n?|\n/);
  const label = /(^|[^\p{L}\p{N}])(?:S\s*\/\s*N|SN|SERIAL(?:\s+(?:NUMBER|NO\.?))?|序列号|出厂编号|产品编号)(?![a-z0-9])/giu;
  // Chinese adjacent field names are allowed without any punctuation before them.
  const zhLabel = /(?:序列号|出厂编号|产品编号)/gu;
  const field = /(?:^|[^\p{L}\p{N}])(?:REF|MODEL|LOT|UDI|CAT(?:ALOG)?\.?\s*NO|MFG|DATE|INPUT|POWER|VOLTAGE|FREQUENCY|(?:S\s*\/\s*N|SN|SERIAL(?:\s+(?:NUMBER|NO\.?))?))\s*(?:[:：#=]|$)|(?:型号|规格|批号|序列号|出厂编号|产品编号|出厂日期|生产日期|电压|频率|制造商|生产厂家|注册证号)\s*[:：]?|\(\d{2,4}\)/giu;
  const result = new Map();
  const add = value => {
    const payload = value.trim().replace(/^(?:\s*[:：#=]\s*)+/, '').trim();
    const match = /^([A-Za-z0-9][A-Za-z0-9./_\-]{2,39})[\s,;，；。]*$/.exec(payload);
    if (!match) return;
    const candidate = match[1];
    if (!/\d/.test(candidate) || !/[A-Za-z0-9]$/.test(candidate)) return;
    if (/^\d{4}[-/]\d{1,2}[-/]\d{1,2}$|^\d+(?:\.\d+)?(?:[VAKWΩ]|Hz|kHz|MHz|mA|mV|VA)(?:[-/]\d+(?:\.\d+)?(?:[VAKWΩ]|Hz|kHz|MHz|mA|mV|VA)?)?$|^\d+(?:\.\d+)?[-/]\d+(?:\.\d+)?(?:[VAKWΩ]|Hz|kHz|MHz|mA|mV|VA)$/i.test(candidate)) return;
    if (/^(?:REF|MODEL|LOT|UDI|CAT|MFG)[.\-_\/]/i.test(candidate)) return;
    if (!result.has(candidate.toUpperCase())) result.set(candidate.toUpperCase(), candidate);
  };
  const firstValue = suffix => {
    field.lastIndex = 0;
    const bound = field.exec(suffix);
    const text = bound ? suffix.slice(0, bound.index) : suffix;
    return text.split(/[\t,;，；]|\s+\|\s+/, 1)[0].trim();
  };
  rows.forEach((row, i) => {
    const labels = new Set();
    for (const m of row.matchAll(label)) labels.add(m.index+m[0].length);
    for (const m of row.matchAll(zhLabel)) labels.add(m.index+m[0].length);
    for (const end of labels) {
      const tail = row.slice(end);
      if (/^\s*[:：#=]?\s*$/.test(tail)) {
        // Only the immediately following line, with no labels or trailing words.
        const next = rows[i+1] ?? '';
        if (next.trim() && firstValue(next) === next.trim()) add(next);
      } else add(firstValue(tail));
    }
    // GS1 UDI serial application identifier. Don't read GTIN (01) or lot (10).
    for (const m of row.matchAll(/\(\s*21\s*\)/g)) {
      const tail = row.slice(m.index+m[0].length);
      if (tail.trim()) add(firstValue(tail));
      else {
        const next = rows[i+1] ?? '';
        if (next.trim() && firstValue(next) === next.trim()) add(next);
      }
    }
  });
  return [...result.values()];
}

export function decideSupplementSerial({
  raw, currentCode, model, manualCode = false, currentCodeIsModelGuess = false,
} = {}) {
  const code = String(currentCode ?? '');
  const key = value => String(value ?? '').trim().normalize('NFKC').toUpperCase();
  const identity = key(code);
  const modelKey = key(model).replace(/[\s./_\-]/g, '');
  const candidates = extractSupplementSerials(raw);
  const status = (action, value = code) => ({action, code:value, candidates});
  if (!candidates.length) return status('none');
  if (candidates.length > 1) return status('conflict');
  const candidate = candidates[0];
  if (key(candidate) === identity) return status('keep');
  if (manualCode) return status('conflict');
  if (!identity) return status('fill',candidate);
  if (currentCodeIsModelGuess && modelKey && identity.replace(/[\s./_\-]/g,'') === modelKey && key(candidate).replace(/[\s./_\-]/g,'') !== modelKey) return status('fill',candidate);
  return status('conflict');
}
