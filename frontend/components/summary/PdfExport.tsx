"use client";
// 위쪽 [PDF로 저장]을 누르면 뜨는 창. 윤성혜 담당
// 글로 읽을 수 있는 PDF를 만들고, 바이브온에서 다시 열 수 있게 프로젝트 파일(project.json)을 첨부한다.
import { useEffect, useRef, useState } from "react";
import { isExample, project } from "@/lib/mock/data";
import type { SavedMeta } from "@/lib/loadResult";
import type { InterviewItem } from "@/lib/types";
import { track } from "@/lib/track";
import type { Include } from "./projectPdf";

const row = { display: "flex", gap: ".55rem", alignItems: "flex-start", margin: ".45rem 0", fontSize: ".95rem" } as const;
const box = { marginTop: ".25rem", width: "1rem", height: "1rem", flex: "none" } as const;

export function PdfExport({ open, onClose, interview, known, meta }: {
  open: boolean;
  onClose: () => void;
  interview: InterviewItem[] | null;
  known: Set<string>;
  meta: SavedMeta | null;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [include, setInclude] = useState<Include>({ intro: true, ready: true, notebook: false });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) {
      setError("");
      d.showModal();
    }
    if (!open && d.open) d.close();
  }, [open]);

  // 예시 프로젝트와 공개 저장소가 아니면 코드가 들어간다고 알린다
  const secret = !isExample() && meta?.private !== false;

  async function save() {
    setBusy(true);
    setError("");
    try {
      const { exportPdf } = await import("./projectPdf");
      const { bytes, name } = await exportPdf({ map: project, interview, known, meta, include });
      const url = URL.createObjectURL(new Blob([bytes as BlobPart], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
      track("pdf_export", {});
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "PDF를 만들지 못했어요. 다시 눌러 주세요.");
    } finally {
      setBusy(false);
    }
  }

  const check = (key: keyof Include, label: string) => (
    <label style={row}>
      <input type="checkbox" style={box} checked={include[key]} disabled={busy}
        onChange={(e) => setInclude({ ...include, [key]: e.target.checked })} />
      {label}
    </label>
  );

  return (
    <dialog ref={ref} className="confirm pdf-export" aria-labelledby="pdf-export-title" style={{ maxWidth: "30rem" }}
      onClose={onClose} onCancel={(e) => { if (busy) e.preventDefault(); }}>
      <h2 id="pdf-export-title">PDF로 저장</h2>
      <p style={{ color: "var(--muted)", fontSize: ".92rem" }}>
        이 PDF를 나중에 바이브온에서 불러오면 분석을 다시 하지 않고 그대로 열려요.
      </p>
      <div style={{ marginTop: ".8rem" }}>
        <label style={{ ...row, color: "var(--muted)" }}>
          <input type="checkbox" style={box} checked disabled />
          지도·질문·답변 예시 (늘 넣어요)
        </label>
        {check("intro", "1분·3분 소개에 쓴 내 글, 선택 이유 비교")}
        {check("ready", "준비됨 표시, 채점 기준")}
        {check("notebook", "오답노트 (내 답변 포함)")}
      </div>
      {secret && (
        <p role="note" style={{ marginTop: ".8rem", background: "var(--bad-soft)", borderLeft: "4px solid var(--bad)", borderRadius: 6, padding: ".6rem .8rem", fontSize: ".9rem" }}>
          비공개 저장소예요. PDF 안에 코드 일부가 들어가니 공유할 때 주의하세요.
        </p>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <div className="row">
        <button type="button" className="cancel" disabled={busy} onClick={onClose}>취소</button>
        <button type="button" className="primary" disabled={busy} onClick={() => void save()}>
          {busy ? "만드는 중" : "저장 (약 2MB)"}
        </button>
      </div>
    </dialog>
  );
}
