// ============ Top HUD — timer, progress, actions ============

const TimerDisplay = ({ seconds, total }) => {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  const pct = (seconds / total) * 100;
  const critical = seconds < 600;
  const warning = seconds < 1800 && !critical;
  const color = critical ? "var(--err)" : warning ? "var(--warn)" : "var(--fg-0)";

  return (
    <div style={{
      display: "flex", alignItems: "center", gap: 14,
      padding: "8px 16px",
      background: "var(--bg-inset)",
      border: `1px solid ${critical ? "color-mix(in oklch, var(--err) 50%, transparent)" : "var(--line)"}`,
      borderRadius: "var(--r-md)",
      boxShadow: critical ? "0 0 16px color-mix(in oklch, var(--err) 40%, transparent)" : "none",
      transition: "all 200ms ease",
    }}>
      <div style={{ position: "relative", width: 32, height: 32 }}>
        <svg viewBox="0 0 32 32" width={32} height={32} style={{ transform: "rotate(-90deg)" }}>
          <circle cx="16" cy="16" r="13" fill="none" stroke="var(--line-soft)" strokeWidth="2" />
          <circle
            cx="16" cy="16" r="13" fill="none"
            stroke={color} strokeWidth="2"
            strokeDasharray={2 * Math.PI * 13}
            strokeDashoffset={2 * Math.PI * 13 * (1 - pct / 100)}
            strokeLinecap="round"
            style={{ transition: "stroke-dashoffset 1s linear, stroke 200ms" }}
          />
        </svg>
        <Icon name="clock" size={14} stroke={color} style={{ position: "absolute", inset: 0, margin: "auto" }} />
      </div>
      <div style={{ lineHeight: 1.1 }}>
        <div style={{ fontSize: 10, color: "var(--fg-3)", letterSpacing: 0.8, textTransform: "uppercase", fontFamily: "var(--f-mono)" }}>Time remaining</div>
        <div style={{
          fontSize: 22, fontFamily: "var(--f-mono)", fontWeight: 500,
          color, fontVariantNumeric: "tabular-nums",
          letterSpacing: -0.5,
        }}>
          {h}:{String(m).padStart(2, "0")}:{String(s).padStart(2, "0")}
        </div>
      </div>
    </div>
  );
};

const Header = ({ seconds, totalSeconds, examTitle, generatedAt, onSubmit, onFlag, isFlagged, answered, total }) => {
  return (
    <header style={{
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      padding: "18px 32px",
      borderBottom: "1px solid var(--line)",
      background: "color-mix(in oklch, var(--bg-0) 70%, transparent)",
      backdropFilter: "blur(12px)",
      position: "sticky",
      top: 0,
      zIndex: 10,
      gap: 24,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 3 }}>
            <Tag color="var(--accent)">● EXAM IN PROGRESS</Tag>
            <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
              generated {generatedAt}
            </span>
          </div>
          <h1 style={{ margin: 0, fontSize: 17, fontWeight: 600, color: "var(--fg-0)", letterSpacing: -0.2 }}>
            {examTitle}
          </h1>
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <TimerDisplay seconds={seconds} total={totalSeconds} />
        <Btn variant="secondary" size="md" icon="flag" onClick={onFlag}
          style={{ color: isFlagged ? "var(--warn)" : undefined, borderColor: isFlagged ? "color-mix(in oklch, var(--warn) 50%, transparent)" : undefined }}>
          {isFlagged ? "Flagged" : "Flag"}
        </Btn>
        <Btn variant="success" size="md" icon="send" onClick={onSubmit}>
          Submit exam
        </Btn>
      </div>
    </header>
  );
};

Object.assign(window, { Header, TimerDisplay });
