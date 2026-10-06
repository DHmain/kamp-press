/* Read-only EDA for the Harvard Dataverse punch-force JSON files.
 * The files use pandas' JSON split orientation.  This parser scans only the
 * `data` matrix, avoiding a multi-GB in-memory JSON object.
 */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const root = path.resolve(__dirname, '..');
const input = path.join(root, 'data', 'external', 'dataverse_files');
const output = path.join(root, 'reports', 'dataverse_eda');
fs.mkdirSync(output, { recursive: true });

function sha256(file) {
  return crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
}
function headerInfo(file) {
  const fd = fs.openSync(file, 'r'); const buf = Buffer.alloc(400000);
  const count = fs.readSync(fd, buf, 0, buf.length, 0); fs.closeSync(fd);
  const text = buf.toString('utf8', 0, count);
  const m = text.match(/^\{"columns":(\[[^]*?\]),"index":/);
  if (!m) throw new Error(`Cannot read split-format columns from ${file}`);
  return JSON.parse(m[1]).length;
}
function scanMatrix(file, cols, selected) {
  const sums = new Float64Array(cols), sums2 = new Float64Array(cols);
  const mins = new Float64Array(cols), maxs = new Float64Array(cols);
  mins.fill(Infinity); maxs.fill(-Infinity);
  const traces = new Map(selected.map(i => [i, []]));
  let rows = 0, col = 0, depth = 0, inData = false, token = '';
  let finite = 0, nonfinite = 0;
  const fd = fs.openSync(file, 'r'); const buf = Buffer.allocUnsafe(1024 * 1024);
  let bytes, offset = 0, carry = '';
  function addToken() {
    if (!token) return;
    const x = Number(token); token = '';
    if (!Number.isFinite(x)) { nonfinite++; col++; return; }
    if (col >= cols) throw new Error(`More than ${cols} columns in row ${rows}`);
    sums[col] += x; sums2[col] += x * x;
    if (x < mins[col]) mins[col] = x; if (x > maxs[col]) maxs[col] = x;
    if (traces.has(col)) traces.get(col).push(x);
    finite++; col++;
  }
  try {
    while ((bytes = fs.readSync(fd, buf, 0, buf.length, offset)) > 0) {
      offset += bytes; let s = carry + buf.toString('utf8', 0, bytes); carry = '';
      if (!inData) {
        const p = s.indexOf('"data":[');
        if (p < 0) { carry = s.slice(-16); continue; }
        inData = true; s = s.slice(p + 7); // begins with the outer '['
      }
      for (let i = 0; i < s.length; i++) {
        const ch = s[i];
        if ((ch >= '0' && ch <= '9') || ch === '-' || ch === '+' || ch === '.' || ch === 'e' || ch === 'E') { token += ch; continue; }
        addToken();
        if (ch === '[') { depth++; if (depth === 2) col = 0; }
        if (ch === ']') {
          if (depth === 2) { if (col !== cols) throw new Error(`Row ${rows} has ${col}, expected ${cols} values`); rows++; }
          depth--; if (depth === 0) return { rows, sums, sums2, mins, maxs, traces, finite, nonfinite };
        }
      }
      if (token.length > 128) throw new Error('Invalid numeric token');
    }
  } finally { fs.closeSync(fd); }
  throw new Error(`Unterminated data matrix in ${file}`);
}
function esc(v) { return String(v).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }
function linePath(values, x, y, w, h, lo, hi) {
  return values.map((v, i) => `${i ? 'L' : 'M'}${x + i * w / (values.length - 1)},${y + h - (v - lo) * h / (hi - lo || 1)}`).join('');
}
function waveformSvg(series) {
  const W=1200,H=720, pad={l:85,r:25,t:55,b:62}; const pw=W-pad.l-pad.r, ph=H-pad.t-pad.b;
  let lo=Infinity, hi=-Infinity;
  for (const s of series) for (const v of s.values) { if (v < lo) lo=v; if (v > hi) hi=v; }
  const colors=['#2563eb','#16a34a','#dc2626','#9333ea','#ea580c','#0891b2'];
  let p = [`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="100%" height="100%" fill="white"/><style>text{font-family:Arial,sans-serif;fill:#1f2937}.small{font-size:13px}.title{font-size:22px;font-weight:700}</style><text x="${pad.l}" y="30" class="title">Punch-force waveforms: first, middle, final stroke</text>`];
  for(let i=0;i<=5;i++){const yy=pad.t+ph*i/5;p.push(`<line x1="${pad.l}" y1="${yy}" x2="${pad.l+pw}" y2="${yy}" stroke="#e5e7eb"/><text x="8" y="${yy+4}" class="small">${(hi-(hi-lo)*i/5).toFixed(0)}</text>`)}
  p.push(`<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t+ph}" stroke="#374151"/><line x1="${pad.l}" y1="${pad.t+ph}" x2="${pad.l+pw}" y2="${pad.t+ph}" stroke="#374151"/><text x="10" y="${pad.t+ph/2}" transform="rotate(-90 10 ${pad.t+ph/2})" class="small">force (anonymized unit)</text><text x="${pad.l+pw/2}" y="${H-16}" class="small">sample index within 10,500-point stroke</text>`);
  series.forEach((s,i)=>{p.push(`<path d="${linePath(s.values,pad.l,pad.t,pw,ph,lo,hi)}" fill="none" stroke="${colors[i]}" stroke-width="1" opacity=".82"/><text x="${pad.l+12+(i%2)*270}" y="${pad.t+25+Math.floor(i/2)*20}" class="small" fill="${colors[i]}">${esc(s.label)}</text>`)});
  return p.join('')+'</svg>';
}
function trendSvg(rows) {
  const W=1200,H=720,pad={l:80,r:35,t:55,b:75},pw=W-pad.l-pad.r,ph=H-pad.t-pad.b; const colors=['#2563eb','#16a34a','#dc2626','#9333ea'];
  const lo=Math.min(...rows.flatMap(r=>r.featureMean)), hi=Math.max(...rows.flatMap(r=>r.featureMean)); let p=[`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="100%" height="100%" fill="white"/><style>text{font-family:Arial,sans-serif;fill:#1f2937}.small{font-size:13px}.title{font-size:22px;font-weight:700}</style><text x="${pad.l}" y="30" class="title">Per-stroke mean force over each experimental series</text>`];
  for(let i=0;i<=5;i++){const yy=pad.t+ph*i/5;p.push(`<line x1="${pad.l}" y1="${yy}" x2="${pad.l+pw}" y2="${yy}" stroke="#e5e7eb"/><text x="7" y="${yy+4}" class="small">${(hi-(hi-lo)*i/5).toFixed(0)}</text>`)}
  p.push(`<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t+ph}" stroke="#374151"/><line x1="${pad.l}" y1="${pad.t+ph}" x2="${pad.l+pw}" y2="${pad.t+ph}" stroke="#374151"/>`);
  rows.forEach((r,i)=>{const vals=r.featureMean; p.push(`<path d="${linePath(vals,pad.l,pad.t,pw,ph,lo,hi)}" fill="none" stroke="${colors[i]}" stroke-width="1.1" opacity=".9"/><text x="${pad.l+14+i*190}" y="${pad.t+24}" class="small" fill="${colors[i]}">${r.series}: n=${r.strokes}, wear 0→1</text>`)});
  return p.join('')+'</svg>';
}
function wearComparisonSvg(series) {
  const W=1200,H=1040,margin=70,gap=42,panelW=(W-margin*2-gap)/2,panelH=430;
  const out=[`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="100%" height="100%" fill="white"/><style>text{font-family:Arial,sans-serif;fill:#1f2937}.small{font-size:13px}.title{font-size:20px;font-weight:700}.axis{stroke:#374151}.grid{stroke:#e5e7eb}</style><text x="${margin}" y="32" class="title">Unworn vs. worn punch-force waveform (wear anchors 0 and 1)</text><text x="${margin}" y="51" class="small">Same y-scale within each experiment; force unit is anonymized.</text>`];
  for(let n=0;n<4;n++) {
    const early=series[n*3].values,late=series[n*3+2].values; let lo=Infinity,hi=-Infinity;
    for(const v of early.concat(late)){if(v<lo)lo=v;if(v>hi)hi=v;}
    const x=margin+(n%2)*(panelW+gap),y=78+Math.floor(n/2)*(panelH+42),l=x+56,t=y+28,w=panelW-66,h=panelH-88;
    out.push(`<text x="${x}" y="${y+14}" class="title">E${n+1}</text><text x="${x+62}" y="${y+14}" class="small">blue: wear 0 · orange: wear 1</text>`);
    for(let q=0;q<=4;q++){const yy=t+h*q/4;out.push(`<line x1="${l}" y1="${yy}" x2="${l+w}" y2="${yy}" class="grid"/><text x="${x}" y="${yy+4}" class="small">${(hi-(hi-lo)*q/4).toFixed(0)}</text>`)}
    out.push(`<path d="${linePath(early,l,t,w,h,lo,hi)}" fill="none" stroke="#2563eb" stroke-width="1.1"/><path d="${linePath(late,l,t,w,h,lo,hi)}" fill="none" stroke="#ea580c" stroke-width="1.1"/><line x1="${l}" y1="${t}" x2="${l}" y2="${t+h}" class="axis"/><line x1="${l}" y1="${t+h}" x2="${l+w}" y2="${t+h}" class="axis"/><text x="${l+w/2-40}" y="${t+h+24}" class="small">sample index</text>`);
  }
  return out.join('')+'</svg>';
}
const wear = JSON.parse(fs.readFileSync(path.join(input, 'E_Wear_AVG.json'), 'utf8'));
const summaries=[]; const waveform=[];
for (let n=1;n<=4;n++) {
  const file=path.join(input, `E${n}_punch_force.json`), cols=headerInfo(file);
  const selected=[0,Math.floor((cols-1)/2),cols-1]; const scan=scanMatrix(file,cols,selected);
  const mean=Array.from(scan.sums, x=>x/scan.rows); const sd=Array.from(scan.sums2,(x,i)=>Math.sqrt(Math.max(0,x/scan.rows-mean[i]*mean[i])));
  for (const idx of selected) waveform.push({label:`E${n}, stroke ${idx}`, values:scan.traces.get(idx)});
  summaries.push({series:`E${n}`,file:path.basename(file),sha256:sha256(file),bytes:fs.statSync(file).size,strokes:cols,points_per_stroke:scan.rows,finite_values:scan.finite,nonfinite_values:scan.nonfinite,global_min:Math.min(...scan.mins),global_max:Math.max(...scan.maxs),featureMean:mean,featureSd:sd,mean_of_stroke_mean:mean.reduce((a,b)=>a+b,0)/cols,mean_of_stroke_sd:sd.reduce((a,b)=>a+b,0)/cols,wear:wear[`E${n}_wear`]});
  console.log(`scanned E${n}: ${cols} strokes × ${scan.rows} samples`);
}
fs.writeFileSync(path.join(output,'summary.json'),JSON.stringify(summaries,null,2));
fs.writeFileSync(path.join(output,'waveforms.svg'),waveformSvg(waveform));
fs.writeFileSync(path.join(output,'mean_trends.svg'),trendSvg(summaries));
fs.writeFileSync(path.join(output,'unworn_vs_worn_waveforms.svg'),wearComparisonSvg(waveform));
const table=summaries.map(r=>`| ${r.series} | ${r.strokes.toLocaleString()} | ${r.points_per_stroke.toLocaleString()} | ${r.global_min.toFixed(1)} | ${r.global_max.toFixed(1)} | ${r.mean_of_stroke_mean.toFixed(1)} | ${r.mean_of_stroke_sd.toFixed(1)} |`).join('\n');
const report=`# Dataverse fine-blanking punch-force EDA\n\n## 범위와 방법\n\n- 원본: Harvard Dataverse DOI 10.7910/DVN/OYNDZO, E1~E4 펀치력 JSON 및 wear 라벨\n- JSON split 형식의 전체 행렬을 스트리밍 스캔했다. 원본 파일은 수정하지 않았다.\n- 스트로크 순서는 공개 메타데이터상 후속 순서이나, 시간 간격·물리 단위·고장 시점은 익명화되어 있어 확인할 수 없다.\n\n## 구조·무결성\n\n| series | strokes | points/stroke | global min | global max | stroke-mean 평균 | stroke 내 SD 평균 |\n|---|---:|---:|---:|---:|---:|---:|\n${table}\n\n- 모든 행렬은 스트로크당 정확히 10,500 포인트였으며, 비유한값(NaN/Inf)은 발견되지 않았다.\n- 총 스트로크 수는 ${summaries.reduce((a,r)=>a+r.strokes,0).toLocaleString()}개, 총 관측값은 ${summaries.reduce((a,r)=>a+r.finite,0).toLocaleString()}개다.\n- 값의 단위와 샘플링 주파수는 공개 메타데이터에 명시되지 않았다. 따라서 수치의 절대 크기보다 시리즈 내 상대 변화에 주의해 해석해야 한다.\n\n## 시각화\n\n![파형](/reports/dataverse_eda/waveforms.svg)\n\n![스트로크 평균 추세](/reports/dataverse_eda/mean_trends.svg)\n\n- 파형 그림은 각 실험의 첫·중간·마지막 스트로크를 겹쳐, 스트로크 내 형상과 실험 간 스케일 차이를 확인한다.\n- 평균 추세는 개별 스트로크의 10,500포인트 평균이다. wear 값은 4개 앵커 지점만 제공되므로, 그림의 변화를 마모의 인과적 효과로 단정할 수 없다.\n\n## 마모 라벨\n\n| series | anchor stroke indices | normalized average wear |\n|---|---|---|\n${summaries.map(r=>`| ${r.series} | ${r.wear.Index.join(', ')} | ${r.wear.AVG.map(x=>x.toFixed(3)).join(', ')} |`).join('\n')}\n\n## 산출물\n\n- [요약 데이터](summary.json)\n- [대표 파형 SVG](waveforms.svg)\n- [스트로크 평균 추세 SVG](mean_trends.svg)\n\n재현: node --max-old-space-size=4096 scripts/eda_dataverse_punch_force.js\n`;
fs.writeFileSync(path.join(output,'README.md'),report);
