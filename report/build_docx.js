// Render report/content.py (exported to JSON) as a Word document.  node report/build_docx.js CONTENT.json OUT.docx
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, AlignmentType, HeadingLevel, Header, Footer, PageNumber,
        BorderStyle, WidthType, ShadingType, LevelFormat, TabStopType } = require("docx");
const C = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const FONT = "Times New Roman", BODY = 22, SMALL = 18;
const REF = Object.fromEntries(C.refs.map(([k, a, y]) => [k, `${a}, ${y}`]));
const GREEK = { "\\theta": "θ", "\\beta": "β" };

// inline markup -> runs: **bold**, *italic*, `code`, $math$, [@cite]
function runs(text, base = {}) {
  const out = []; const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\$[^$]+\$|\[@[^\]]+\])/g; let last = 0, m;
  const push = (t, o = {}) => t && out.push(new TextRun({ text: t, font: FONT, size: BODY, ...base, ...o }));
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index)); const s = m[0];
    if (s.startsWith("**")) push(s.slice(2, -2), { bold: true });
    else if (s.startsWith("`")) push(s.slice(1, -1), { font: "Courier New", size: (base.size || BODY) - 2 });
    else if (s.startsWith("$")) {
      // tiny math: letters italic, \theta/\beta as Greek, X_y as subscript
      const parts = s.slice(1, -1).split(/(_\\?[a-zA-Z]+)/);
      for (const p of parts) {
        if (p.startsWith("_")) push(GREEK[p.slice(1)] || p.slice(1), { italics: true, subScript: true });
        else push(p.replace(/\\[a-z]+/g, g => GREEK[g] || g), { italics: /^[A-Za-z]$/.test(p) || /\\(theta|beta)/.test(p) });
      }
    }
    else if (s.startsWith("[@")) { push("(" + s.slice(2, -1).split(",").map(k => REF[k.trim()]).join("; ") + ")"); }
    else push(s.slice(1, -1), { italics: true });
    last = m.index + s.length;
  }
  push(text.slice(last)); return out;
}
const para = (text, o = {}) => new Paragraph({ children: runs(text, o.run), spacing: { after: 120, line: 264 }, alignment: AlignmentType.JUSTIFIED, ...o.p });
const border = { style: BorderStyle.SINGLE, size: 4, color: "999999" }, none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };

function table(key, n) {
  const T = C.tables[key], W = 9360, widths = T.widths.map(w => Math.round(w / 100 * W)); widths[widths.length - 1] += W - widths.reduce((a, b) => a + b, 0);
  const row = (cells, head) => new TableRow({ tableHeader: head, cantSplit: true, children: cells.map((c, i) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, margins: { top: 50, bottom: 50, left: 90, right: 90 },
    shading: head ? { fill: "E8E8E8", type: ShadingType.CLEAR, color: "auto" } : undefined,
    borders: { top: head ? border : none, bottom: border, left: none, right: none },
    children: [new Paragraph({ children: runs(c, { size: SMALL, bold: head }) })] })) });
  const caption = new Paragraph({ keepNext: true, spacing: { before: 200, after: 80 }, children: runs(T.caption, { size: SMALL }) });
  return [caption, new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, rows: [row(T.header, true), ...T.rows.map(r => row(r, false))] }),
          new Paragraph({ spacing: { after: 120 }, children: [] })];
}

const body = [
  new Paragraph({ heading: HeadingLevel.TITLE, alignment: AlignmentType.LEFT, children: [new TextRun({ text: C.title, font: FONT, size: 34 })] }),
  new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: C.authors, font: FONT, size: BODY, bold: true })] }),
  new Paragraph({ spacing: { after: 360 }, children: [new TextRun({ text: C.affil, font: FONT, size: BODY })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Abstract", font: FONT, size: 24, smallCaps: true })] }),
  para(C.abstract, { p: { indent: { left: 720, right: 720 }, spacing: { after: 240, line: 252 } } }),
];
let tableNo = 0;
C.sections.forEach(([head, blocks], si) => {
  let sub = 0;
  body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: `${si + 1}   ${head}`, font: FONT })] }));
  for (const b of blocks) {
    const [k, v] = b;
    if (k === "p") body.push(para(v));
    else if (k === "sub") body.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: `${si + 1}.${++sub}   ${v}`, font: FONT })] }));
    else if (k === "bullets") v.forEach(x => body.push(new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 80, line: 264 }, alignment: AlignmentType.JUSTIFIED, children: runs(x) })));
    else if (k === "eq") body.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 160 },
        tabStops: [{ type: TabStopType.RIGHT, position: 9360 }], children: [
          ["min"], ["θ", "sub"], ["  "], ["E", "it"], ["x", "sub"], ["["], ["D", "it"], ["("], ["R", "it"], ["θ", "sub"], ["("], ["x", "it"], [")) ]      subject to      "],
          ["V", "it"], ["("], ["x", "it"], [", "], ["R", "it"], ["θ", "sub"], ["("], ["x", "it"], [")) = 1"], ["\t(1)"]
        ].map(([t, f]) => new TextRun({ text: t, font: FONT, size: BODY, italics: f === "it" || f === "sub", subScript: f === "sub" })) }));
    else if (k === "table") body.push(...table(v, ++tableNo));
    else if (k === "code") body.push(new Paragraph({ indent: { left: 720 }, spacing: { after: 120 }, children: [new TextRun({ text: v, font: "Courier New", size: 20 })] }));
  }
});
body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: "References", font: FONT })] }));
for (const [, , , t] of C.refs) body.push(new Paragraph({ indent: { left: 360, hanging: 360 }, spacing: { after: 100 }, children: [new TextRun({ text: t, font: FONT, size: 20 })] }));

const doc = new Document({
  title: C.title, creator: C.authors,
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 34 }, paragraph: { spacing: { before: 240, after: 240 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 26, smallCaps: true }, paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 22, smallCaps: true }, paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    headers: { default: new Header({ children: [new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "000000", space: 2 } }, children: [new TextRun({ text: C.header, font: FONT, size: 20 })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
    children: body,
  }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(process.argv[3], b); console.log("wrote", process.argv[3], b.length, "bytes"); });
