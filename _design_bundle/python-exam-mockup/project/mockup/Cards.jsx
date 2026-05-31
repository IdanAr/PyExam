// ============ MCQ Card ============

const MCQCard = ({ q, idx, total, answer, onAnswer }) => {
  const subjectColor = window.SUBJECT_COLORS[q.subject] || "var(--accent)";
  const hasCode = q.code_snippet && q.code_snippet.trim();

  return (
    <article style={{
      background: "var(--bg-1)",
      border: "1px solid var(--line)",
      borderRadius: "var(--r-lg)",
      overflow: "hidden",
      boxShadow: "var(--shadow-1)",
    }}>
      {/* card header */}
      <div style={{
        display: "flex", alignItems: "center", justifyContent: "space-between",
        padding: "14px 22px",
        borderBottom: "1px solid var(--line-soft)",
        background: "var(--bg-2)",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{
            fontFamily: "var(--f-mono)", fontSize: 11, color: "var(--fg-2)",
            letterSpacing: 0.6, textTransform: "uppercase",
          }}>
            Question {String(idx + 1).padStart(2, "0")} / {String(total).padStart(2, "0")}
          </span>
          <span style={{ width: 1, height: 12, background: "var(--line)" }} />
          <Tag color={subjectColor}>{q.subject}</Tag>
        </div>
        <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
          2 pts
        </span>
      </div>

      {/* question body */}
      <div style={{ padding: "22px 26px 26px" }}>
        <p style={{
          margin: "0 0 18px", fontSize: 16, lineHeight: 1.55,
          color: "var(--fg-0)", fontWeight: 500,
          textWrap: "pretty",
        }}>
          {q.question}
        </p>

        {hasCode && (
          <div style={{ marginBottom: 22 }}>
            <CodeBlock code={q.code_snippet} />
          </div>
        )}

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {Object.entries(q.options).map(([key, val]) => {
            const selected = answer === key;
            return (
              <button
                key={key}
                onClick={() => onAnswer(key)}
                style={{
                  display: "grid",
                  gridTemplateColumns: "32px 1fr auto",
                  alignItems: "center",
                  gap: 14,
                  padding: "14px 16px",
                  background: selected ? "color-mix(in oklch, var(--accent) 12%, var(--bg-2))" : "var(--bg-2)",
                  border: `1px solid ${selected ? "var(--accent)" : "var(--line)"}`,
                  borderRadius: "var(--r-md)",
                  color: "var(--fg-0)",
                  textAlign: "left",
                  fontSize: 14,
                  transition: "all 120ms ease",
                  boxShadow: selected ? "0 0 0 1px var(--accent), 0 0 16px var(--accent-glow)" : "none",
                  cursor: "pointer",
                  fontFamily: "inherit",
                }}
                onMouseEnter={(e) => { if (!selected) { e.currentTarget.style.borderColor = "var(--line-strong)"; e.currentTarget.style.background = "var(--bg-3)"; } }}
                onMouseLeave={(e) => { if (!selected) { e.currentTarget.style.borderColor = "var(--line)"; e.currentTarget.style.background = "var(--bg-2)"; } }}
              >
                <span style={{
                  width: 28, height: 28,
                  borderRadius: 8,
                  display: "grid", placeItems: "center",
                  fontFamily: "var(--f-mono)", fontSize: 13, fontWeight: 600,
                  background: selected ? "var(--accent)" : "var(--bg-inset)",
                  color: selected ? "white" : "var(--fg-2)",
                  border: `1px solid ${selected ? "var(--accent)" : "var(--line-soft)"}`,
                  transition: "all 120ms ease",
                }}>{key}</span>
                <span style={{ lineHeight: 1.45, fontFamily: /^[\[\{\(\-0-9'"]/.test(val) ? "var(--f-mono)" : "inherit" }}>
                  {val}
                </span>
                {selected && (
                  <span style={{ color: "var(--accent)", display: "flex", alignItems: "center", gap: 4, fontSize: 11, fontFamily: "var(--f-mono)", letterSpacing: 0.4 }}>
                    <Icon name="check" size={12} /> SELECTED
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>
    </article>
  );
};

// ============ Code card ============

const CodeCard = ({ q, idx, total, answer, onAnswer, mcqTotal }) => {
  const subjectColor = window.SUBJECT_COLORS[q.subject] || "var(--accent)";
  const [focused, setFocused] = React.useState(false);

  const handleKeyDown = (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const start = e.target.selectionStart;
      const end = e.target.selectionEnd;
      const newVal = answer.substring(0, start) + "    " + answer.substring(end);
      onAnswer(newVal);
      setTimeout(() => { e.target.selectionStart = e.target.selectionEnd = start + 4; }, 0);
    }
  };

  const lineCount = (answer || "").split("\n").length;

  return (
    <article style={{
      background: "var(--bg-1)",
      border: "1px solid var(--line)",
      borderRadius: "var(--r-lg)",
      overflow: "hidden",
      boxShadow: "var(--shadow-1)",
    }}>
      <div style={{
        display: "flex", alignItems: "center", justifyContent: "space-between",
        padding: "14px 22px",
        borderBottom: "1px solid var(--line-soft)",
        background: "var(--bg-2)",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontFamily: "var(--f-mono)", fontSize: 11, color: "var(--fg-2)", letterSpacing: 0.6, textTransform: "uppercase" }}>
            Code · {String(idx + 1).padStart(2, "0")} / 06
          </span>
          <span style={{ width: 1, height: 12, background: "var(--line)" }} />
          <Tag color={subjectColor}>{q.subject}</Tag>
        </div>
        <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
          0–10 pts
        </span>
      </div>

      <div style={{ padding: "22px 26px 26px" }}>
        <p style={{ margin: "0 0 14px", fontSize: 16, color: "var(--fg-0)", fontWeight: 500, textWrap: "pretty" }}>
          {q.prompt}
        </p>

        <div style={{ marginBottom: 8, display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.5, textTransform: "uppercase" }}>Expected stdout</span>
          <span style={{ flex: 1, height: 1, background: "var(--line-soft)" }} />
        </div>
        <pre style={{
          margin: "0 0 22px",
          padding: "14px 16px",
          background: "color-mix(in oklch, var(--info) 8%, var(--bg-inset))",
          border: "1px dashed color-mix(in oklch, var(--info) 40%, transparent)",
          borderRadius: "var(--r-md)",
          fontFamily: "var(--f-mono)",
          fontSize: 13,
          color: "var(--info)",
          lineHeight: 1.55,
          overflow: "auto",
        }}>{q.expected_output}</pre>

        {/* editor */}
        <div style={{
          border: `1px solid ${focused ? "var(--accent)" : "var(--line)"}`,
          borderRadius: "var(--r-md)",
          overflow: "hidden",
          background: "var(--bg-inset)",
          transition: "border-color 120ms",
          boxShadow: focused ? "0 0 0 1px var(--accent), 0 0 20px var(--accent-glow)" : "none",
        }}>
          <div style={{
            display: "flex", alignItems: "center", justifyContent: "space-between",
            padding: "8px 14px",
            borderBottom: "1px solid var(--line-soft)",
            background: "var(--bg-2)",
            fontSize: 11, fontFamily: "var(--f-mono)", color: "var(--fg-3)",
          }}>
            <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ display: "inline-flex", gap: 4 }}>
                <span style={{ width: 8, height: 8, borderRadius: 4, background: "oklch(0.65 0.17 25)" }} />
                <span style={{ width: 8, height: 8, borderRadius: 4, background: "oklch(0.80 0.15 80)" }} />
                <span style={{ width: 8, height: 8, borderRadius: 4, background: "oklch(0.75 0.15 145)" }} />
              </span>
              answer.py
            </span>
            <span style={{ display: "flex", gap: 14 }}>
              <span>Python 3.12</span>
              <span>{lineCount} {lineCount === 1 ? "line" : "lines"}</span>
              <span>UTF-8</span>
            </span>
          </div>
          <textarea
            value={answer || ""}
            onChange={(e) => onAnswer(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => setFocused(true)}
            onBlur={() => setFocused(false)}
            placeholder="# Write your Python code here.  Tab inserts 4 spaces.&#10;&#10;print('hello world')"
            spellCheck={false}
            style={{
              width: "100%",
              minHeight: 200,
              resize: "vertical",
              border: "none",
              outline: "none",
              padding: "16px 18px",
              background: "transparent",
              color: "var(--fg-0)",
              fontFamily: "var(--f-mono)",
              fontSize: 13,
              lineHeight: 1.65,
              tabSize: 4,
            }}
          />
        </div>
        <div style={{ marginTop: 10, display: "flex", alignItems: "center", gap: 10, fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
          <Icon name="sparkle" size={12} stroke="var(--accent)" />
          Graded by Claude · matched against expected output · bonus for clean code
        </div>
      </div>
    </article>
  );
};

Object.assign(window, { MCQCard, CodeCard });
