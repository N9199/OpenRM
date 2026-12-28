// This policy affects the display only. Source heights are integer millimetres.
const original = new URLSearchParams(globalThis.location?.search).has("original");
const estimates = new WeakMap();
export function applyTemporal(rows, metres) {
  for (const row of rows) {
    const h = metres?.[row[0]];
    if (Number.isFinite(h) && h >= 3 && h <= 90) estimates.set(row,h);
    else estimates.delete(row);
  }
}
const fieldHeights=new WeakMap();
export function applyField(rows,plan,bases){
  for(const row of rows){
    const opening=plan.openings?.[row[0]];
    if(opening?.cap && bases[row[0]])fieldHeights.set(row,Math.max(7,opening.ceiling+1.8-bases[row[0]][0]));
  }
}
export function resolve(row, edits) {
  const [id, , mm, levels] = row;
  if (!original && edits[id]) return [edits[id], 3];
  if (row[6] && !original) return [row[6]/1000,4];
  if (mm) return [mm / 1000, 0];
  if (!original && !levels && estimates.has(row)) return [estimates.get(row),5];
  if(!original && !levels && fieldHeights.has(row))return [fieldHeights.get(row),6];
  return levels ? [levels * 3.2, 1] : [7, 2];
}
export function visible(rows) {
  // One audited pilot exception. The unpartitioned envelope has the same height.
  const parts = new Set([
    553633715, 553633717, 553633719, 553633721, 553633722, 553633724, 553633726,
    553633727, 553633729, 553633731, 553633733, 553633734, 553634596,
  ]);
  if (!rows.some(([id, , h]) => id === 1179710949 && h === 300000)) return rows;
  return rows.filter(
    ([id, , h, , , part]) => !(part && h === 300000 && parts.has(id)),
  );
}
export const colors = ["#008b85", "#7669c9", "#e9ab53", "#ee4874", "#98450a", "#427ad9", "#b35533"];
