// ============ Sidebar — question navigator ============

const QuestionNavItem = ({ idx, q, isActive, isAnswered, isFlagged, type, onClick }) => {
  const subjectColor = window.SUBJECT_COLORS[q.subject] || "var(--accent)";
  return (
    <button
      onClick={onClick}
      style={{
        display: "grid",
        gridTemplateColumns: "28px 1fr auto",
        alignItems: "center",
        gap: 10,
        width: "100%",
        padding: "8px 10px",
        border: "1px solid transparent",
        borderRadius: "var(--r-sm)",
        background: isActive ? "var(--bg-3)" : "transparent",
        borderColor: isActive ? "var(--line)" : "transparent",
        color: "var(--fg-1)",
        textAlign: "left",
        transition: "background 120ms",
      }}
      onMouseEnter={(e) => { if (!isActive) e.currentTarget.style.background = "var(--bg-2)"; }}
      onMouseLeave={(e) => { if (!isActive) e.currentTarget.style.background = "transparent"; }}
    >
      <span style={{
        fontFamily: "var(--f-mono)",
        fontSize: 11,
        color: "var(--fg-2)",
        width: 28,
        textAlign: "center",
        padding: "3px 0",
        borderRadius: 4,
        background: isAnswered ? "color-mix(in oklch, var(--ok) 18%, transparent)" : "var(--bg-inset)",
        border: `1px solid ${isAnswered ? "color-mix(in oklch, var(--ok) 35%, transparent)" : "var(--line-soft)"}`,
        color: isAnswered ? "var(--ok)" : "var(--fg-2)",
      }}>
        {type === "code" ? `C${idx + 1}` : String(idx + 1).padStart(2, "0")}
      </span>
      <span style={{
        fontSize: 12,
        color: isActive ? "var(--fg-0)" : "var(--fg-2)",
        overflow: "hidden",
        textOverflow: "ellipsis",
        whiteSpace: "nowrap",
      }}>
        <span style={{
          display: "inline-block",
          width: 6, height: 6, borderRadius: "50%",
          background: subjectColor, marginRight: 6, verticalAlign: "middle",
        }} />
        {q.subject}
      </span>
      {isFlagged && <Icon name="flag" size={12} stroke="var(--warn)" />}
    </button>
  );
};

const Sidebar = ({ exam, activeIdx, answered, flagged, onSelect }) => {
  return (
    <aside style={{
      width: 280,
      background: "var(--bg-1)",
      borderRight: "1px solid var(--line)",
      display: "flex",
      flexDirection: "column",
      height: "100vh",
      position: "sticky",
      top: 0,
    }}>
      {/* logo */}
      <div style={{
        padding: "16px 18px",
        borderBottom: "1px solid var(--line)",
        display: "flex", alignItems: "center", gap: 10,
      }}>
        <div style={{
          width: 30, height: 30, borderRadius: 8,
          background: "linear-gradient(135deg, var(--accent), oklch(0.55 0.18 250))",
          display: "grid", placeItems: "center",
          boxShadow: "0 0 20px var(--accent-glow)",
          color: "white",
        }}>
          <Icon name="bolt" size={16} strokeWidth={2} />
        </div>
        <div style={{ lineHeight: 1.15 }}>
          <div style={{ fontWeight: 600, color: "var(--fg-0)", fontSize: 14 }}>Pyxam</div>
          <div style={{ fontSize: 10.5, color: "var(--fg-3)", letterSpacing: 0.6, textTransform: "uppercase", fontFamily: "var(--f-mono)" }}>Python Exam Platform</div>
        </div>
      </div>

      {/* progress summary */}
      <div style={{ padding: "14px 18px", borderBottom: "1px solid var(--line)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--fg-3)", marginBottom: 8, fontFamily: "var(--f-mono)", letterSpacing: 0.4, textTransform: "uppercase" }}>
          <span>Progress</span>
          <span>{answered.filter(Boolean).length}/{exam.mcq.length + exam.code.length}</span>
        </div>
        <div style={{ height: 4, background: "var(--bg-inset)", borderRadius: 2, overflow: "hidden" }}>
          <div style={{
            height: "100%",
            width: `${(answered.filter(Boolean).length / (exam.mcq.length + exam.code.length)) * 100}%`,
            background: "linear-gradient(90deg, var(--accent), oklch(0.80 0.18 310))",
            transition: "width 240ms ease",
            boxShadow: "0 0 8px var(--accent-glow)",
          }} />
        </div>
      </div>

      {/* nav list */}
      <div style={{ flex: 1, overflowY: "auto", padding: "12px 10px" }}>
        <div style={{ fontSize: 11, color: "var(--fg-3)", padding: "6px 10px", fontFamily: "var(--f-mono)", letterSpacing: 0.6, textTransform: "uppercase", display: "flex", alignItems: "center", gap: 6 }}>
          <Icon name="list" size={12} /> Multiple Choice · {exam.mcq.length}
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 2, marginBottom: 14 }}>
          {exam.mcq.map((q, i) => (
            <QuestionNavItem
              key={i}
              idx={i}
              q={q}
              type="mcq"
              isActive={activeIdx === i}
              isAnswered={!!answered[i]}
              isFlagged={flagged[i]}
              onClick={() => onSelect(i)}
            />
          ))}
        </div>

        <div style={{ fontSize: 11, color: "var(--fg-3)", padding: "6px 10px", fontFamily: "var(--f-mono)", letterSpacing: 0.6, textTransform: "uppercase", display: "flex", alignItems: "center", gap: 6 }}>
          <Icon name="code" size={12} /> Code · {exam.code.length}
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
          {exam.code.map((q, i) => {
            const flatIdx = exam.mcq.length + i;
            return (
              <QuestionNavItem
                key={i}
                idx={i}
                q={q}
                type="code"
                isActive={activeIdx === flatIdx}
                isAnswered={!!answered[flatIdx]}
                isFlagged={flagged[flatIdx]}
                onClick={() => onSelect(flatIdx)}
              />
            );
          })}
        </div>
      </div>

      {/* footer */}
      <div style={{ padding: "12px 18px", borderTop: "1px solid var(--line)", display: "flex", alignItems: "center", gap: 8, fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
        <span style={{ width: 6, height: 6, borderRadius: 3, background: "var(--ok)", boxShadow: "0 0 6px var(--ok)" }} />
        SESSION LIVE · claude-sonnet-4-5
      </div>
    </aside>
  );
};

Object.assign(window, { Sidebar });
