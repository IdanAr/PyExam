// ============ Shared UI primitives ============

const Icon = ({ name, size = 16, stroke = "currentColor", strokeWidth = 1.75 }) => {
  const paths = {
    play: <polygon points="6 4 20 12 6 20 6 4" />,
    check: <polyline points="4 12 10 18 20 6" />,
    x: <><line x1="6" y1="6" x2="18" y2="18" /><line x1="18" y1="6" x2="6" y2="18" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><polyline points="12 7 12 12 15 14" /></>,
    code: <><polyline points="8 7 3 12 8 17" /><polyline points="16 7 21 12 16 17" /><line x1="14" y1="5" x2="10" y2="19" /></>,
    list: <><line x1="8" y1="6" x2="20" y2="6" /><line x1="8" y1="12" x2="20" y2="12" /><line x1="8" y1="18" x2="20" y2="18" /><circle cx="4" cy="6" r="1" fill="currentColor" /><circle cx="4" cy="12" r="1" fill="currentColor" /><circle cx="4" cy="18" r="1" fill="currentColor" /></>,
    sparkle: <path d="M12 3 L13.5 9 L20 10.5 L13.5 12 L12 18 L10.5 12 L4 10.5 L10.5 9 Z" />,
    flag: <><path d="M5 21V4h13l-3 4 3 4H5" /></>,
    arrow_right: <><line x1="5" y1="12" x2="19" y2="12" /><polyline points="13 6 19 12 13 18" /></>,
    arrow_left: <><line x1="19" y1="12" x2="5" y2="12" /><polyline points="11 6 5 12 11 18" /></>,
    chart: <><line x1="4" y1="20" x2="4" y2="10" /><line x1="10" y1="20" x2="10" y2="4" /><line x1="16" y1="20" x2="16" y2="14" /><line x1="22" y1="20" x2="2" y2="20" /></>,
    refresh: <><polyline points="20 5 20 10 15 10" /><path d="M20 10A8 8 0 1 0 18 17" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1" /></>,
    history: <><path d="M3 12A9 9 0 1 0 6 5.3" /><polyline points="3 4 3 10 9 10" /><polyline points="12 7 12 12 16 14" /></>,
    send: <><line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" /></>,
    book: <path d="M4 4h10a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H4V4zM4 4v13M18 8h2" />,
    logo: <><path d="M12 3 L21 8 V16 L12 21 L3 16 V8 Z" /><path d="M12 3 V21 M3 8 L21 16 M3 16 L21 8" strokeWidth="0.8" opacity="0.5" /></>,
    python: <><path d="M12 3c-3 0-5 1-5 3v3h6v1H5c-2 0-3 2-3 5s1 5 3 5h2v-3c0-2 2-3 4-3h4c2 0 3-1 3-3V6c0-2-2-3-6-3z"/><circle cx="9" cy="6" r="0.8" fill="currentColor" stroke="none" /></>,
    grid: <><rect x="3" y="3" width="7" height="7" /><rect x="14" y="3" width="7" height="7" /><rect x="3" y="14" width="7" height="7" /><rect x="14" y="14" width="7" height="7" /></>,
    zap: <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />,
    trophy: <><path d="M7 4h10v4a5 5 0 0 1-10 0V4z" /><path d="M5 6H3a3 3 0 0 0 3 3M19 6h2a3 3 0 0 1-3 3" /><path d="M9 17h6M10 17v3h4v-3" /></>,
    bolt: <polygon points="13 2 4 14 11 14 10 22 20 10 13 10 13 2" />,
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={stroke} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0 }}>
      {paths[name]}
    </svg>
  );
};

const Tag = ({ children, color, variant = "soft" }) => {
  const c = color || "var(--accent)";
  const style = variant === "soft"
    ? { color: c, background: `color-mix(in oklch, ${c} 14%, transparent)`, border: `1px solid color-mix(in oklch, ${c} 30%, transparent)` }
    : { color: c, border: `1px solid ${c}`, background: "transparent" };
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: 6,
      fontFamily: "var(--f-mono)", fontSize: 11, letterSpacing: 0.3,
      padding: "2px 8px", borderRadius: 999, textTransform: "uppercase",
      fontWeight: 500, ...style,
    }}>
      {children}
    </span>
  );
};

const Btn = ({ children, variant = "primary", size = "md", icon, iconRight, onClick, disabled, style }) => {
  const sizes = {
    sm: { padding: "6px 12px", fontSize: 12, height: 30 },
    md: { padding: "9px 16px", fontSize: 13, height: 38 },
    lg: { padding: "12px 22px", fontSize: 14, height: 46 },
  };
  const variants = {
    primary: {
      background: "linear-gradient(180deg, var(--accent) 0%, var(--accent-dim) 100%)",
      color: "white",
      border: "1px solid oklch(0.80 0.18 290 / 0.6)",
      boxShadow: "0 2px 8px var(--accent-glow), inset 0 1px 0 rgba(255,255,255,.15)",
    },
    secondary: {
      background: "var(--bg-2)",
      color: "var(--fg-0)",
      border: "1px solid var(--line)",
    },
    ghost: {
      background: "transparent",
      color: "var(--fg-1)",
      border: "1px solid transparent",
    },
    danger: {
      background: "color-mix(in oklch, var(--err) 15%, transparent)",
      color: "var(--err)",
      border: "1px solid color-mix(in oklch, var(--err) 40%, transparent)",
    },
    success: {
      background: "linear-gradient(180deg, var(--ok) 0%, color-mix(in oklch, var(--ok) 80%, black) 100%)",
      color: "oklch(0.18 0.04 145)",
      border: "1px solid color-mix(in oklch, var(--ok) 70%, transparent)",
      boxShadow: "0 2px 8px color-mix(in oklch, var(--ok) 40%, transparent), inset 0 1px 0 rgba(255,255,255,.2)",
      fontWeight: 600,
    },
  };
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      style={{
        display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8,
        borderRadius: "var(--r-md)", fontWeight: 500, fontFamily: "var(--f-sans)",
        transition: "all 120ms ease", whiteSpace: "nowrap",
        opacity: disabled ? 0.4 : 1,
        cursor: disabled ? "not-allowed" : "pointer",
        ...sizes[size], ...variants[variant], ...style,
      }}
      onMouseEnter={(e) => !disabled && (e.currentTarget.style.filter = "brightness(1.1)")}
      onMouseLeave={(e) => (e.currentTarget.style.filter = "")}
    >
      {icon && <Icon name={icon} size={size === "lg" ? 18 : 14} />}
      {children}
      {iconRight && <Icon name={iconRight} size={size === "lg" ? 18 : 14} />}
    </button>
  );
};

// Syntax-highlighted code block — minimal tokenizer
const CodeBlock = ({ code, lang = "python", padded = true, small = false }) => {
  const tokens = React.useMemo(() => {
    const KW = new Set(["if","elif","else","while","for","in","return","def","class","import","from","as","print","and","or","not","is","None","True","False","lambda","try","except","finally","with","continue","break","pass","yield","raise","global","nonlocal"]);
    const BUILTIN = new Set(["range","len","str","int","float","list","dict","set","tuple","print","map","filter","sum","min","max","enumerate","zip","type","sorted","abs","round","open","input","bool"]);
    const lines = code.split("\n");
    return lines.map((line, li) => {
      const parts = [];
      let i = 0;
      while (i < line.length) {
        const rest = line.slice(i);
        // comment
        const cm = rest.match(/^#[^\n]*/);
        if (cm) { parts.push(["cmt", cm[0]]); i += cm[0].length; continue; }
        // string
        const sm = rest.match(/^(['"])((?:\\.|(?!\1).)*)\1/);
        if (sm) { parts.push(["str", sm[0]]); i += sm[0].length; continue; }
        // number
        const nm = rest.match(/^\d+\.?\d*/);
        if (nm) { parts.push(["num", nm[0]]); i += nm[0].length; continue; }
        // identifier
        const im = rest.match(/^[A-Za-z_][A-Za-z0-9_]*/);
        if (im) {
          const w = im[0];
          const kind = KW.has(w) ? "kw" : BUILTIN.has(w) ? "bi" : "id";
          parts.push([kind, w]);
          i += w.length; continue;
        }
        // operator/punct
        const om = rest.match(/^[+\-*/%=<>!&|^~]+/);
        if (om) { parts.push(["op", om[0]]); i += om[0].length; continue; }
        // whitespace/other
        parts.push(["t", rest[0]]); i += 1;
      }
      return { li, parts };
    });
  }, [code]);

  const colorOf = {
    kw: "oklch(0.78 0.16 290)",     // violet - keywords
    bi: "oklch(0.82 0.14 200)",     // cyan - builtins
    str: "oklch(0.82 0.14 140)",    // lime - strings
    num: "oklch(0.82 0.14 60)",     // amber - numbers
    cmt: "var(--fg-3)",
    op: "oklch(0.80 0.02 265)",
    id: "var(--fg-0)",
    t: "var(--fg-0)",
  };

  return (
    <div style={{
      background: "var(--bg-inset)",
      border: "1px solid var(--line-soft)",
      borderRadius: "var(--r-md)",
      padding: padded ? "14px 14px 14px 0" : 0,
      fontFamily: "var(--f-mono)",
      fontSize: small ? 12 : 13,
      lineHeight: 1.65,
      overflow: "auto",
      position: "relative",
    }}>
      <pre style={{ margin: 0, display: "grid", gridTemplateColumns: "auto 1fr", gap: "0 14px" }}>
        {tokens.map(({ li, parts }) => (
          <React.Fragment key={li}>
            <span style={{
              userSelect: "none", textAlign: "right",
              color: "var(--fg-3)", paddingLeft: 14, paddingRight: 4,
              borderRight: "1px solid var(--line-soft)",
              minWidth: 24,
            }}>{li + 1}</span>
            <code style={{ whiteSpace: "pre" }}>
              {parts.map(([k, v], idx) => (
                <span key={idx} style={{ color: colorOf[k] }}>{v}</span>
              ))}
              {parts.length === 0 ? " " : null}
            </code>
          </React.Fragment>
        ))}
      </pre>
    </div>
  );
};

Object.assign(window, { Icon, Tag, Btn, CodeBlock });
