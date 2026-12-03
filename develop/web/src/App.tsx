import { useCallback, useEffect, useMemo, useState } from "react";

type IconName =
  | "bell"
  | "book"
  | "calendar"
  | "chevron"
  | "close"
  | "dashboard"
  | "download"
  | "menu"
  | "money"
  | "people"
  | "plus"
  | "search"
  | "settings"
  | "trend";

const iconPaths: Record<IconName, React.ReactNode> = {
  bell: (
    <>
      <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
      <path d="M10 21h4" />
    </>
  ),
  book: (
    <>
      <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
      <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z" />
    </>
  ),
  calendar: (
    <>
      <path d="M8 2v4M16 2v4M3 10h18" />
      <rect x="3" y="4" width="18" height="18" rx="2" />
    </>
  ),
  chevron: <path d="m9 18 6-6-6-6" />,
  close: <path d="M18 6 6 18M6 6l12 12" />,
  dashboard: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
      <rect x="14" y="14" width="7" height="7" rx="1" />
    </>
  ),
  download: (
    <>
      <path d="M12 3v12m0 0 4-4m-4 4-4-4" />
      <path d="M5 21h14" />
    </>
  ),
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  money: (
    <>
      <rect x="2" y="6" width="20" height="12" rx="2" />
      <path d="M12 10v4M9 12h6M6 9v6M18 9v6" />
    </>
  ),
  people: (
    <>
      <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
    </>
  ),
  plus: <path d="M12 5v14M5 12h14" />,
  search: (
    <>
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-4-4" />
    </>
  ),
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.83 2.83-.06-.06a1.7 1.7 0 0 0-1.88-.34 1.7 1.7 0 0 0-1 1.55V21h-4v-.08a1.7 1.7 0 0 0-1-1.55 1.7 1.7 0 0 0-1.88.34l-.06.06-2.83-2.83.06-.06A1.7 1.7 0 0 0 4.6 15a1.7 1.7 0 0 0-1.55-1H3v-4h.08a1.7 1.7 0 0 0 1.55-1 1.7 1.7 0 0 0-.34-1.88l-.06-.06 2.83-2.83.06.06A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-1.55V3h4v.08a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.88-.34l.06-.06 2.83 2.83-.06.06A1.7 1.7 0 0 0 19.4 9a1.7 1.7 0 0 0 1.55 1H21v4h-.08a1.7 1.7 0 0 0-1.52 1Z" />
    </>
  ),
  trend: (
    <>
      <path d="m3 17 6-6 4 4 8-8" />
      <path d="M15 7h6v6" />
    </>
  ),
};

function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {iconPaths[name]}
    </svg>
  );
}

type ApiState =
  | { kind: "checking" }
  | { kind: "online"; replica: string; ms: number }
  | { kind: "offline" };

// Observa que réplica respondió.
function useApiStatus() {
  const [state, setState] = useState<ApiState>({ kind: "checking" });

  const check = useCallback(async () => {
    const started = performance.now();
    try {
      const response = await fetch("/api", {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      let replica = response.headers.get("x-served-by") ?? "";
      try {
        const data = await response.clone().json();
        if (typeof data?.hostname === "string") replica = data.hostname;
      } catch {
        /* la respuesta no es JSON: se conserva el encabezado */
      }
      setState({ kind: "online", replica, ms: Math.round(performance.now() - started) });
    } catch {
      setState({ kind: "offline" });
    }
  }, []);

  useEffect(() => {
    check();
    const id = window.setInterval(check, 20000);
    return () => window.clearInterval(id);
  }, [check]);

  return { state, check };
}

function ApiStatus({ tone = "light" }: { tone?: "light" | "dark" }) {
  const { state, check } = useApiStatus();
  const dark = tone === "dark";
  const dot =
    state.kind === "online"
      ? "bg-[#3fae82]"
      : state.kind === "offline"
        ? "bg-[#e0605c]"
        : "bg-[#e3a33b]";
  const label =
    state.kind === "online"
      ? "Plataforma en línea"
      : state.kind === "offline"
        ? "Sin conexión con el servidor"
        : "Verificando servidor…";
  const detail =
    state.kind === "online"
      ? `${state.replica ? `Réplica ${state.replica} · ` : ""}${state.ms} ms`
      : state.kind === "offline"
        ? "Revisa que los contenedores estén activos."
        : "";

  return (
    <div
      role="status"
      aria-live="polite"
      className={`flex items-center gap-3 rounded-xl border px-3 py-2.5 ${
        dark ? "border-white/15 bg-white/5" : "border-[#e4e8e6] bg-white"
      }`}
    >
      <span className={`size-2.5 shrink-0 rounded-full ${dot}`} aria-hidden="true" />
      <div className="min-w-0 flex-1">
        <p className={`text-[13px] font-bold ${dark ? "text-white" : "text-[#27332f]"}`}>{label}</p>
        {detail && (
          <p className={`truncate text-[12px] ${dark ? "text-white/70" : "text-[#5e6965]"}`}>
            {detail}
          </p>
        )}
      </div>
      <button
        type="button"
        onClick={check}
        className={`rounded-lg px-2.5 py-1.5 text-[12px] font-bold ${
          dark ? "text-white hover:bg-white/10" : "text-[#5e52cb] hover:bg-[#f0eeff]"
        }`}
      >
        Actualizar
      </button>
    </div>
  );
}

const navItems: { label: string; icon: IconName }[] = [
  { label: "Resumen", icon: "dashboard" },
  { label: "Oferta académica", icon: "book" },
  { label: "Grupos y cupos", icon: "people" },
  { label: "Inscripciones", icon: "calendar" },
  { label: "Pagos", icon: "money" },
];

const groups = [
  {
    code: "ING-B2",
    course: "Inglés Conversacional B2",
    area: "Idiomas",
    teacher: "Mariana Ortiz",
    schedule: "Lun · Mié 17:00",
    occupied: 27,
    capacity: 30,
    color: "bg-[#e9e7ff] text-[#6257d9]",
  },
  {
    code: "EXC-A1",
    course: "Excel para negocios",
    area: "Tecnología",
    teacher: "Ricardo León",
    schedule: "Mar · Jue 18:30",
    occupied: 18,
    capacity: 24,
    color: "bg-[#dcf6ec] text-[#208269]",
  },
  {
    code: "MKT-04",
    course: "Marketing digital",
    area: "Negocios",
    teacher: "Lucía Herrera",
    schedule: "Sábado 09:00",
    occupied: 14,
    capacity: 25,
    color: "bg-[#fff0d8] text-[#975814]",
  },
  {
    code: "FOT-02",
    course: "Fotografía documental",
    area: "Artes",
    teacher: "Tomás Medina",
    schedule: "Viernes 16:00",
    occupied: 21,
    capacity: 22,
    color: "bg-[#ffe4e6] text-[#b43e4c]",
  },
];

const activity = [
  {
    initials: "AV",
    title: "Ana Vázquez completó su pago",
    detail: "Inglés Conversacional B2 · $1,850",
    time: "Hace 8 min",
    color: "bg-[#e9e7ff] text-[#6257d9]",
  },
  {
    initials: "JR",
    title: "Javier Ríos apartó un lugar",
    detail: "Excel para negocios · vence en 12 min",
    time: "Hace 14 min",
    color: "bg-[#dcf6ec] text-[#208269]",
  },
  {
    initials: "SO",
    title: "Sara Olvera solicitó una baja",
    detail: "Marketing digital · pendiente de revisión",
    time: "Hace 36 min",
    color: "bg-[#fff0d8] text-[#975814]",
  },
];

function Sidebar({
  active,
  onChange,
  open,
  onClose,
  onExit,
}: {
  active: string;
  onChange: (label: string) => void;
  open: boolean;
  onClose: () => void;
  onExit: () => void;
}) {
  return (
    <>
      {open && (
        <button
          className="fixed inset-0 z-30 bg-[#17201d]/30 backdrop-blur-sm lg:hidden"
          onClick={onClose}
          aria-label="Cerrar menú"
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-[260px] flex-col border-r border-[#e5e9e7] bg-white px-4 py-6 transition-transform duration-300 lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="mb-10 flex items-center justify-between px-2">
          <div className="flex items-center gap-3">
            <div className="grid size-10 place-items-center rounded-xl bg-[#6658d9] text-white shadow-[0_7px_16px_rgba(102,88,217,.24)]">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                <path d="M5 7.5 12 4l7 3.5-7 3.5-7-3.5Z" fill="currentColor" />
                <path
                  d="M7 10v5.5c2.8 2.1 7.2 2.1 10 0V10M19 8v6"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                />
              </svg>
            </div>
            <div>
              <p className="text-[20px] font-extrabold leading-none tracking-[-.04em] text-[#1d2925]">
                SIGA
              </p>
              <p className="mt-1 text-[12px] font-bold text-[#5f6965]">
                Gestión académica
              </p>
            </div>
          </div>
          <button
            className="rounded-lg p-2 text-[#65716d] lg:hidden"
            onClick={onClose}
            aria-label="Cerrar menú"
          >
            <Icon name="close" />
          </button>
        </div>

        <p className="mb-3 px-3 text-[12px] font-bold text-[#5f6965]">
          Espacio de trabajo
        </p>
        <nav className="space-y-1">
          {navItems.map((item) => (
            <button
              key={item.label}
              onClick={() => {
                onChange(item.label);
                onClose();
              }}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-[14px] font-semibold transition-colors ${
                active === item.label
                  ? "bg-[#efedff] text-[#5c50cc]"
                  : "text-[#66716d] hover:bg-[#f4f6f5] hover:text-[#24312c]"
              }`}
            >
              <Icon name={item.icon} size={19} />
              {item.label}
            </button>
          ))}
        </nav>

        <div className="mt-auto">
          <button
            onClick={onExit}
            className="mb-1 flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-[14px] font-semibold text-[#66716d] hover:bg-[#f4f6f5]"
          >
            <Icon name="chevron" size={19} />
            Ir al sitio público
          </button>
          <button className="mb-5 flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-[14px] font-semibold text-[#66716d] hover:bg-[#f4f6f5]">
            <Icon name="settings" size={19} />
            Configuración
          </button>
          <div className="mb-3">
            <ApiStatus tone="light" />
          </div>
          <div className="rounded-2xl border border-[#e4e8e6] bg-[#f8faf9] p-3">
            <div className="flex items-center gap-3">
              <div className="grid size-9 shrink-0 place-items-center rounded-full bg-[#203e35] text-[13px] font-bold text-white">
                LM
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-[13px] font-bold text-[#27332f]">Laura Méndez</p>
                <p className="truncate text-[12px] text-[#606965]">Administradora</p>
              </div>
              <Icon name="chevron" size={15} />
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}

function StatCard({
  label,
  value,
  note,
  icon,
  tone,
}: {
  label: string;
  value: string;
  note: string;
  icon: IconName;
  tone: string;
}) {
  return (
    <article className="rounded-2xl border border-[#e4e8e6] bg-white p-5 shadow-[0_8px_28px_rgba(28,44,38,.035)]">
      <div className="mb-5 flex items-start justify-between">
        <div className={`grid size-10 place-items-center rounded-xl ${tone}`}>
          <Icon name={icon} size={19} />
        </div>
        <span className="flex items-center gap-1 rounded-full bg-[#e7f8ef] px-2 py-1 text-[12px] font-bold text-[#278365]">
          <Icon name="trend" size={12} />
          8.2%
        </span>
      </div>
      <p className="text-[14px] font-semibold text-[#606966]">{label}</p>
      <p className="mt-1 text-[27px] font-extrabold tracking-[-.04em] text-[#202c28]">{value}</p>
      <p className="mt-1 text-[12px] text-[#606965]">{note}</p>
    </article>
  );
}

function Dashboard({ onExit }: { onExit: () => void }) {
  const [activeNav, setActiveNav] = useState("Resumen");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [query, setQuery] = useState("");
  const [period, setPeriod] = useState("2027-1");
  const [showNewGroup, setShowNewGroup] = useState(false);
  const [notice, setNotice] = useState("");

  const visibleGroups = useMemo(() => {
    const search = query.trim().toLowerCase();
    if (!search) return groups;
    return groups.filter((group) =>
      [group.code, group.course, group.area, group.teacher]
        .join(" ")
        .toLowerCase()
        .includes(search),
    );
  }, [query]);

  const notify = (message: string) => {
    setNotice(message);
    window.setTimeout(() => setNotice(""), 2800);
  };

  return (
    <div className="min-h-screen bg-[#f6f8f7] text-[#24312c]">
      <Sidebar
        active={activeNav}
        onChange={setActiveNav}
        open={mobileMenu}
        onClose={() => setMobileMenu(false)}
        onExit={onExit}
      />

      <main className="min-h-screen lg:ml-[260px]">
        <header className="sticky top-0 z-20 flex h-[72px] items-center justify-between border-b border-[#e5e9e7] bg-white/90 px-5 backdrop-blur-md sm:px-8">
          <div className="flex items-center gap-3">
            <button
              className="rounded-xl border border-[#e2e7e4] p-2 text-[#54615c] lg:hidden"
              onClick={() => setMobileMenu(true)}
              aria-label="Abrir menú"
            >
              <Icon name="menu" />
            </button>
            <div className="relative hidden sm:block">
              <Icon name="search" size={18} />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Buscar alumno, grupo o curso..."
                className="w-[290px] border-0 bg-transparent py-2 pl-8 pr-3 text-[13px] text-[#293630] outline-none placeholder:text-[#606965]"
              />
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="relative hidden sm:block">
              <select
                value={period}
                onChange={(event) => setPeriod(event.target.value)}
                className="appearance-none rounded-xl border border-[#e2e7e4] bg-white py-2.5 pl-4 pr-9 text-[13px] font-bold text-[#48544f] outline-none focus:border-[#6658d9]"
              >
                <option>2026-1</option>
                <option>2026-2</option>
                <option>2027-1</option>
              </select>
              <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 rotate-90 text-[#606965]">
                <Icon name="chevron" size={13} />
              </span>
            </div>
            <button
              onClick={() => notify("No tienes notificaciones pendientes")}
              className="relative grid size-10 place-items-center rounded-xl border border-[#e2e7e4] bg-white text-[#56625d] transition hover:bg-[#f6f8f7]"
              aria-label="Notificaciones"
            >
              <Icon name="bell" size={18} />
              <span className="absolute right-2 top-2 size-1.5 rounded-full bg-[#ee6b62] ring-2 ring-white" />
            </button>
            <div className="hidden h-8 w-px bg-[#e5e8e6] sm:block" />
            <div className="hidden items-center gap-2.5 sm:flex">
              <div className="grid size-9 place-items-center rounded-full bg-[#203e35] text-[13px] font-bold text-white">
                LM
              </div>
              <div>
                <p className="text-[13px] font-bold">Laura Méndez</p>
                <p className="text-[11px] text-[#5f6965]"> </p>
              </div>
            </div>
          </div>
        </header>

        <div className="mx-auto max-w-[1440px] px-5 py-7 sm:px-8 lg:px-10 lg:py-9">
          <section className="mb-8 flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
            <div>
              <div className="mb-2 flex items-center gap-2">
                <span className="size-2 rounded-full bg-[#32a77d]" />
                <span className="text-[12px] font-bold text-[#5e6a65]">
                  Ciclo activo · {period}
                </span>
              </div>
              <h1 className="text-[28px] font-extrabold tracking-[-.045em] text-[#1d2925] sm:text-[34px]">
                Hola, Laura
              </h1>
              <p className="mt-1 text-[14px] text-[#606965]">
                Esto es lo que está pasando hoy en tu institución.
              </p>
            </div>
            <button
              onClick={() => setShowNewGroup(true)}
              className="flex w-fit items-center gap-2 rounded-xl bg-[#6658d9] px-4 py-3 text-[13px] font-bold text-white shadow-[0_8px_18px_rgba(102,88,217,.24)] transition hover:-translate-y-0.5 hover:bg-[#594bc9]"
            >
              <Icon name="plus" size={17} />
              Crear nuevo grupo
            </button>
          </section>

          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Alumnos activos"
              value="1,248"
              note="+94 este periodo"
              icon="people"
              tone="bg-[#e9e7ff] text-[#6257d9]"
            />
            <StatCard
              label="Grupos abiertos"
              value="38"
              note="En 6 áreas académicas"
              icon="book"
              tone="bg-[#dcf6ec] text-[#208269]"
            />
            <StatCard
              label="Inscripciones"
              value="486"
              note="32 apartados por confirmar"
              icon="calendar"
              tone="bg-[#fff0d8] text-[#975814]"
            />
            <StatCard
              label="Ingresos del ciclo"
              value="$842k"
              note="MXN · 96% conciliado"
              icon="money"
              tone="bg-[#ffe4e6] text-[#b43e4c]"
            />
          </section>

          <section className="mt-5 grid gap-5 xl:grid-cols-[1.65fr_1fr]">
            <article className="rounded-2xl border border-[#e4e8e6] bg-white p-5 shadow-[0_8px_28px_rgba(28,44,38,.035)] sm:p-6">
              <div className="mb-7 flex items-start justify-between">
                <div>
                  <h2 className="text-[15px] font-extrabold text-[#25312d]">
                    Inscripciones del periodo
                  </h2>
                  <p className="mt-1 text-[12px] text-[#5f6965]">
                    Evolución acumulada durante las últimas 6 semanas
                  </p>
                </div>
                <button
                  onClick={() => notify("Reporte preparado para descargar")}
                  className="flex items-center gap-1.5 rounded-lg border border-[#e2e7e4] px-3 py-2 text-[12px] font-bold text-[#65716c] hover:bg-[#f7f9f8]"
                >
                  <Icon name="download" size={14} />
                  Exportar
                </button>
              </div>
              <div className="relative h-[210px]">
                <div className="absolute inset-0 flex flex-col justify-between pb-7">
                  {[500, 375, 250, 125, 0].map((value) => (
                    <div key={value} className="flex items-center gap-3">
                      <span className="w-7 text-right text-[11px] text-[#5f6965]">{value}</span>
                      <div className="h-px flex-1 bg-[#edf0ee]" />
                    </div>
                  ))}
                </div>
                <svg
                  className="absolute bottom-7 left-10 h-[160px] w-[calc(100%-2.5rem)] overflow-visible"
                  viewBox="0 0 600 160"
                  preserveAspectRatio="none"
                  aria-label="Gráfica ascendente de inscripciones"
                >
                  <defs>
                    <linearGradient id="chartFill" x1="0" x2="0" y1="0" y2="1">
                      <stop offset="0%" stopColor="#7164df" stopOpacity=".23" />
                      <stop offset="100%" stopColor="#7164df" stopOpacity="0" />
                    </linearGradient>
                  </defs>
                  <path
                    d="M0 144 C55 137 65 120 120 126 S190 92 240 101 S330 78 360 71 S430 52 480 58 S550 22 600 17 V160 H0Z"
                    fill="url(#chartFill)"
                  />
                  <path
                    d="M0 144 C55 137 65 120 120 126 S190 92 240 101 S330 78 360 71 S430 52 480 58 S550 22 600 17"
                    fill="none"
                    stroke="#6658d9"
                    strokeWidth="3"
                    strokeLinecap="round"
                  />
                  {[0, 120, 240, 360, 480, 600].map((cx, index) => {
                    const cy = [144, 126, 101, 71, 58, 17][index];
                    return (
                      <circle
                        key={cx}
                        cx={cx}
                        cy={cy}
                        r="4"
                        fill="white"
                        stroke="#6658d9"
                        strokeWidth="2.5"
                      />
                    );
                  })}
                </svg>
                <div className="absolute bottom-0 left-10 right-0 flex justify-between text-[11px] text-[#5f6965]">
                  <span>13 ene</span>
                  <span>20 ene</span>
                  <span>27 ene</span>
                  <span>3 feb</span>
                  <span>10 feb</span>
                  <span>17 feb</span>
                </div>
              </div>
            </article>

            <article className="rounded-2xl border border-[#e4e8e6] bg-white p-5 shadow-[0_8px_28px_rgba(28,44,38,.035)] sm:p-6">
              <div className="mb-6 flex items-start justify-between">
                <div>
                  <h2 className="text-[15px] font-extrabold text-[#25312d]">Actividad reciente</h2>
                  <p className="mt-1 text-[12px] text-[#5f6965]">Movimientos en tiempo real</p>
                </div>
                <span className="mt-1 flex items-center gap-1.5 text-[11px] font-bold text-[#217358]">
                  <span className="size-1.5 animate-pulse rounded-full bg-[#32a77d]" />
                  EN VIVO
                </span>
              </div>
              <div className="space-y-5">
                {activity.map((item) => (
                  <div key={item.title} className="flex gap-3">
                    <div
                      className={`grid size-9 shrink-0 place-items-center rounded-full text-[12px] font-bold ${item.color}`}
                    >
                      {item.initials}
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[13px] font-bold text-[#38443f]">{item.title}</p>
                      <p className="mt-1 truncate text-[11px] text-[#5f6965]">{item.detail}</p>
                      <p className="mt-1 text-[10px] font-semibold text-[#616966]">{item.time}</p>
                    </div>
                  </div>
                ))}
              </div>
              <button
                onClick={() => notify("Estás viendo la actividad más reciente")}
                className="mt-6 w-full rounded-xl border border-[#e3e7e5] py-2.5 text-[12px] font-bold text-[#6559ce] transition hover:bg-[#f4f2ff]"
              >
                Ver toda la actividad
              </button>
            </article>
          </section>

          <section className="mt-5 overflow-hidden rounded-2xl border border-[#e4e8e6] bg-white shadow-[0_8px_28px_rgba(28,44,38,.035)]">
            <div className="flex flex-col justify-between gap-4 border-b border-[#edf0ee] p-5 sm:flex-row sm:items-center sm:px-6">
              <div>
                <h2 className="text-[15px] font-extrabold text-[#25312d]">
                  Grupos con mayor ocupación
                </h2>
                <p className="mt-1 text-[12px] text-[#5f6965]">
                  Monitorea los cupos próximos a agotarse
                </p>
              </div>
              <div className="relative sm:hidden">
                <span className="absolute left-3 top-1/2 -translate-y-1/2 text-[#606965]">
                  <Icon name="search" size={15} />
                </span>
                <input
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder="Buscar grupos..."
                  className="w-full rounded-lg border border-[#e2e7e4] py-2 pl-9 pr-3 text-[13px] outline-none focus:border-[#6658d9]"
                />
              </div>
              <button
                onClick={() => setActiveNav("Grupos y cupos")}
                className="hidden items-center gap-1 text-[12px] font-bold text-[#6257d9] sm:flex"
              >
                Ver todos <Icon name="chevron" size={13} />
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[780px] border-collapse">
                <thead>
                  <tr className="bg-[#fafbfa] text-left text-[11px] font-bold text-[#5f6965]">
                    <th className="px-6 py-3.5">Grupo / Curso</th>
                    <th className="px-4 py-3.5">Docente</th>
                    <th className="px-4 py-3.5">Horario</th>
                    <th className="px-4 py-3.5">Ocupación</th>
                    <th className="px-6 py-3.5 text-right">Estado</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleGroups.map((group) => {
                    const percent = Math.round((group.occupied / group.capacity) * 100);
                    return (
                      <tr
                        key={group.code}
                        className="border-t border-[#f0f2f1] text-[13px] transition hover:bg-[#fbfcfb]"
                      >
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-3">
                            <span
                              className={`grid size-9 place-items-center rounded-lg text-[11px] font-extrabold ${group.color}`}
                            >
                              {group.code.slice(0, 3)}
                            </span>
                            <div>
                              <p className="font-bold text-[#35413d]">{group.course}</p>
                              <p className="mt-0.5 text-[11px] text-[#606965]">
                                {group.code} · {group.area}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="px-4 py-4 font-medium text-[#5e6965]">{group.teacher}</td>
                        <td className="px-4 py-4 text-[#5f6965]">{group.schedule}</td>
                        <td className="px-4 py-4">
                          <div className="flex items-center gap-3">
                            <div className="h-1.5 w-20 overflow-hidden rounded-full bg-[#ebeeec]">
                              <div
                                className={`h-full rounded-full ${
                                  percent >= 90 ? "bg-[#e56d68]" : "bg-[#6a5cdb]"
                                }`}
                                style={{ width: `${percent}%` }}
                              />
                            </div>
                            <span className="font-bold text-[#505c57]">
                              {group.occupied}/{group.capacity}
                            </span>
                          </div>
                        </td>
                        <td className="px-6 py-4 text-right">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-bold ${
                              percent >= 90
                                ? "bg-[#ffe8e8] text-[#b73b3b]"
                                : "bg-[#e7f8ef] text-[#278365]"
                            }`}
                          >
                            {percent >= 90 ? "Casi lleno" : "Disponible"}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              {visibleGroups.length === 0 && (
                <div className="py-12 text-center text-[13px] text-[#606965]">
                  No encontramos grupos para “{query}”.
                </div>
              )}
            </div>
          </section>
        </div>
      </main>

      {showNewGroup && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#15201c]/40 p-5 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-2xl">
            <div className="mb-6 flex items-center justify-between">
              <div>
                <p className="text-lg font-extrabold tracking-[-.03em]">Crear nuevo grupo</p>
                <p className="mt-1 text-[13px] text-[#606965]">
                  Agrega una nueva oferta al periodo activo.
                </p>
              </div>
              <button
                onClick={() => setShowNewGroup(false)}
                className="rounded-xl bg-[#f2f4f3] p-2 text-[#63706a]"
                aria-label="Cerrar"
              >
                <Icon name="close" size={18} />
              </button>
            </div>
            <form
              className="space-y-4"
              onSubmit={(event) => {
                event.preventDefault();
                setShowNewGroup(false);
                notify("El nuevo grupo se guardó como borrador");
              }}
            >
              <label className="block">
                <span className="mb-1.5 block text-[12px] font-bold text-[#59655f]">Curso</span>
                <select
                  required
                  className="w-full rounded-xl border border-[#dfe4e1] bg-white px-3 py-3 text-[13px] outline-none focus:border-[#6658d9]"
                >
                  <option value="">Selecciona un curso</option>
                  <option>Inglés Conversacional B2</option>
                  <option>Excel para negocios</option>
                  <option>Marketing digital</option>
                </select>
              </label>
              <div className="grid grid-cols-2 gap-3">
                <label className="block">
                  <span className="mb-1.5 block text-[12px] font-bold text-[#59655f]">Código</span>
                  <input
                    required
                    placeholder="Ej. ING-B3"
                    className="w-full rounded-xl border border-[#dfe4e1] px-3 py-3 text-[13px] outline-none focus:border-[#6658d9]"
                  />
                </label>
                <label className="block">
                  <span className="mb-1.5 block text-[12px] font-bold text-[#59655f]">
                    Cupo máximo
                  </span>
                  <input
                    required
                    type="number"
                    min="1"
                    placeholder="25"
                    className="w-full rounded-xl border border-[#dfe4e1] px-3 py-3 text-[13px] outline-none focus:border-[#6658d9]"
                  />
                </label>
              </div>
              <label className="block">
                <span className="mb-1.5 block text-[12px] font-bold text-[#59655f]">Docente</span>
                <input
                  required
                  placeholder="Buscar docente..."
                  className="w-full rounded-xl border border-[#dfe4e1] px-3 py-3 text-[13px] outline-none focus:border-[#6658d9]"
                />
              </label>
              <div className="flex gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowNewGroup(false)}
                  className="flex-1 rounded-xl border border-[#e0e5e2] py-3 text-[13px] font-bold text-[#69746f]"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="flex-1 rounded-xl bg-[#6658d9] py-3 text-[13px] font-bold text-white"
                >
                  Guardar grupo
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div
        className={`fixed bottom-5 right-5 z-[60] rounded-xl bg-[#26342f] px-4 py-3 text-[13px] font-semibold text-white shadow-xl transition-all ${
          notice ? "translate-y-0 opacity-100" : "pointer-events-none translate-y-3 opacity-0"
        }`}
      >
        {notice}
      </div>
    </div>
  );
}

type Page = "home" | "catalog" | "login" | "dashboard";

const publicCourses = [
  {
    category: "Idiomas",
    title: "Inglés Conversacional B2",
    teacher: "Mariana Ortiz",
    schedule: "Lun y mié · 17:00",
    duration: "12 semanas",
    price: "$1,850",
    places: 3,
    accent: "from-[#6356d4] to-[#958af0]",
    code: "Hello!",
  },
  {
    category: "Tecnología",
    title: "Excel para negocios",
    teacher: "Ricardo León",
    schedule: "Mar y jue · 18:30",
    duration: "8 semanas",
    price: "$1,490",
    places: 6,
    accent: "from-[#17745d] to-[#56b692]",
    code: "=SUMA",
  },
  {
    category: "Negocios",
    title: "Marketing digital",
    teacher: "Lucía Herrera",
    schedule: "Sábados · 09:00",
    duration: "10 semanas",
    price: "$1,690",
    places: 11,
    accent: "from-[#d0732a] to-[#efb55a]",
    code: "#Crece",
  },
  {
    category: "Artes",
    title: "Fotografía documental",
    teacher: "Tomás Medina",
    schedule: "Viernes · 16:00",
    duration: "6 semanas",
    price: "$1,250",
    places: 1,
    accent: "from-[#a94352] to-[#e98288]",
    code: "f/2.8",
  },
  {
    category: "Bienestar",
    title: "Nutrición consciente",
    teacher: "Andrea Villa",
    schedule: "Miércoles · 19:00",
    duration: "5 semanas",
    price: "$990",
    places: 8,
    accent: "from-[#4a7440] to-[#9cb970]",
    code: "Vive",
  },
  {
    category: "Tecnología",
    title: "Diseño de experiencias UX",
    teacher: "Paula Ibarra",
    schedule: "Sábados · 10:30",
    duration: "10 semanas",
    price: "$1,990",
    places: 4,
    accent: "from-[#286b91] to-[#79bad6]",
    code: "UX/UI",
  },
];

function Brand({ light = false }: { light?: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <div
        className={`grid size-10 place-items-center rounded-xl ${
          light ? "bg-white text-[#594ec0]" : "bg-[#6658d9] text-white"
        }`}
      >
        <svg width="23" height="23" viewBox="0 0 24 24" fill="none">
          <path d="M5 7.5 12 4l7 3.5-7 3.5-7-3.5Z" fill="currentColor" />
          <path
            d="M7 10v5.5c2.8 2.1 7.2 2.1 10 0V10M19 8v6"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
        </svg>
      </div>
      <div>
        <p
          className={`text-[20px] font-extrabold leading-none tracking-[-.04em] ${
            light ? "text-white" : "text-[#1d2925]"
          }`}
        >
          SIGA
        </p>
        <p
          className={`mt-1 text-[11px] font-bold ${
            light ? "text-white/72" : "text-[#5f6965]"
          }`}
        >
           
        </p>
      </div>
    </div>
  );
}

function PublicHeader({ page, navigate }: { page: Page; navigate: (page: Page) => void }) {
  const [open, setOpen] = useState(false);
  return (
    <header className="sticky top-0 z-40 border-b border-[#e8ebe9] bg-[#fbfcfb]/90 backdrop-blur-xl">
      <div className="mx-auto flex h-[76px] max-w-[1240px] items-center justify-between px-5 sm:px-8">
        <button onClick={() => navigate("home")} aria-label="Ir al inicio">
          <Brand />
        </button>
        <nav className="hidden items-center gap-8 md:flex">
          <button
            onClick={() => navigate("home")}
            className={`text-[14px] font-bold ${
              page === "home" ? "text-[#5e52cb]" : "text-[#62706a]"
            }`}
          >
            Inicio
          </button>
          <button
            onClick={() => navigate("catalog")}
            className={`text-[14px] font-bold ${
              page === "catalog" ? "text-[#5e52cb]" : "text-[#62706a]"
            }`}
          >
            Cursos
          </button>
          <a href="#como-funciona" className="text-[14px] font-bold text-[#62706a]">
            Cómo funciona
          </a>
          <a href="#nosotros" className="text-[14px] font-bold text-[#62706a]">
            Nosotros
          </a>
        </nav>
        <div className="hidden items-center gap-3 md:flex">
          <button
            onClick={() => navigate("login")}
            className="px-3 py-2 text-[13px] font-bold text-[#59665f]"
          >
            Iniciar sesión
          </button>
          <button
            onClick={() => navigate("catalog")}
            className="rounded-xl bg-[#6658d9] px-4 py-3 text-[13px] font-bold text-white shadow-[0_7px_18px_rgba(102,88,217,.22)]"
          >
            Explorar cursos
          </button>
        </div>
        <button
          onClick={() => setOpen(!open)}
          className="rounded-xl border border-[#e1e5e3] p-2.5 text-[#48554f] md:hidden"
          aria-label="Abrir navegación"
        >
          <Icon name={open ? "close" : "menu"} />
        </button>
      </div>
      {open && (
        <nav className="border-t border-[#e8ebe9] bg-white px-5 py-4 md:hidden">
          {[
            ["Inicio", "home"],
            ["Cursos", "catalog"],
            ["Iniciar sesión", "login"],
          ].map(([label, target]) => (
            <button
              key={target}
              onClick={() => {
                navigate(target as Page);
                setOpen(false);
              }}
              className="block w-full rounded-xl px-3 py-3 text-left text-[13px] font-bold text-[#54615c] hover:bg-[#f4f6f5]"
            >
              {label}
            </button>
          ))}
        </nav>
      )}
    </header>
  );
}

function CourseCard({
  course,
  onEnroll,
}: {
  course: (typeof publicCourses)[number];
  onEnroll: () => void;
}) {
  return (
    <article className="group overflow-hidden rounded-[22px] border border-[#e4e8e6] bg-white shadow-[0_12px_35px_rgba(34,49,43,.05)] transition duration-300 hover:-translate-y-1 hover:shadow-[0_18px_45px_rgba(34,49,43,.1)]">
      <div
        className={`relative flex h-40 items-end overflow-hidden bg-gradient-to-br ${course.accent} p-5`}
      >
        <div className="absolute -right-8 -top-12 size-40 rounded-full border-[28px] border-white/10" />
        <div className="absolute right-12 top-8 size-16 rotate-12 rounded-2xl bg-white/10" />
        <span className="relative text-[34px] font-extrabold tracking-[-.06em] text-white/90">
          {course.code}
        </span>
        <span className="absolute left-5 top-5 rounded-full bg-white/18 px-3 py-1.5 text-[11px] font-bold text-white backdrop-blur-sm">
          {course.category}
        </span>
      </div>
      <div className="p-5">
        <h3 className="text-[18px] font-extrabold tracking-[-.025em] text-[#23302b]">
          {course.title}
        </h3>
        <p className="mt-1.5 text-[13px] text-[#606965]">Con {course.teacher}</p>
        <div className="my-4 grid grid-cols-2 gap-2 border-y border-[#edf0ee] py-3 text-[11px] font-semibold text-[#69756f]">
          <span className="flex items-center gap-1.5">
            <Icon name="calendar" size={13} />
            {course.schedule}
          </span>
          <span className="flex items-center gap-1.5">
            <Icon name="book" size={13} />
            {course.duration}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-[11px] text-[#606965]">Desde</p>
            <p className="text-[16px] font-extrabold text-[#26332e]">
              {course.price}
              <span className="ml-1 text-[11px] font-medium text-[#606965]">MXN</span>
            </p>
          </div>
          <button
            onClick={onEnroll}
            className="rounded-xl bg-[#f0eeff] px-3.5 py-2.5 text-[12px] font-bold text-[#5e52cb] transition group-hover:bg-[#6658d9] group-hover:text-white"
          >
            Ver curso
          </button>
        </div>
        <p
          className={`mt-3 text-[11px] font-bold ${
            course.places <= 3 ? "text-[#be3531]" : "text-[#278365]"
          }`}
        >
          {course.places <= 3
            ? `Solo ${course.places} lugares disponibles`
            : `${course.places} lugares disponibles`}
        </p>
      </div>
    </article>
  );
}

function PublicFooter({ navigate }: { navigate: (page: Page) => void }) {
  return (
    <footer className="bg-[#182721] px-5 pb-8 pt-14 text-white sm:px-8">
      <div className="mx-auto grid max-w-[1180px] gap-10 border-b border-white/10 pb-12 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
        <div>
          <Brand light />
          <p className="mt-5 max-w-xs text-[13px] leading-6 text-white/68">
            Formación práctica para convertir tu curiosidad en nuevas habilidades y oportunidades.
          </p>
        </div>
        <div>
          <p className="mb-4 text-[12px] font-bold text-white/62">
            Explora
          </p>
          <button
            onClick={() => navigate("catalog")}
            className="block py-1.5 text-[13px] text-white/80"
          >
            Todos los cursos
          </button>
          <button className="block py-1.5 text-[13px] text-white/80">Áreas académicas</button>
          <button className="block py-1.5 text-[13px] text-white/80">Calendario</button>
        </div>
        <div>
          <p className="mb-4 text-[12px] font-bold text-white/62">
            Academia
          </p>
          <button className="block py-1.5 text-[13px] text-white/80">Nuestra historia</button>
          <button className="block py-1.5 text-[13px] text-white/80">Profesores</button>
          <button className="block py-1.5 text-[13px] text-white/80">Contacto</button>
        </div>
        <div>
          <p className="mb-4 text-[12px] font-bold text-white/62">
            Soporte
          </p>
          <button className="block py-1.5 text-[13px] text-white/80">Centro de ayuda</button>
          <button className="block py-1.5 text-[13px] text-white/80">Aviso de privacidad</button>
          <button
            onClick={() => navigate("login")}
            className="block py-1.5 text-[13px] text-white/80"
          >
            Acceso administrativo
          </button>
        </div>
      </div>
      <div className="mx-auto flex max-w-[1180px] flex-col justify-between gap-3 pt-7 sm:items-center text-[11px] text-white/60 sm:flex-row">
        <p>© 2026  . Todos los derechos reservados.</p>
        <p>Ciudad de México · México</p>
        <ApiStatus tone="dark" />
      </div>
    </footer>
  );
}

function HomePage({ navigate }: { navigate: (page: Page) => void }) {
  return (
    <div className="bg-[#fbfcfb]">
      <PublicHeader page="home" navigate={navigate} />
      <main>
        <section className="relative overflow-hidden bg-[#f1f3ee]">
          <div className="mx-auto grid min-h-[650px] max-w-[1400px] lg:grid-cols-[.92fr_1.08fr]">
            <div className="relative z-10 flex flex-col justify-center px-5 py-20 sm:px-12 lg:pl-[max(4rem,calc((100vw-1240px)/2))] lg:pr-12">
              <div className="mb-6 flex w-fit items-center gap-2 rounded-full border border-[#d9ded7] bg-white/80 px-3 py-2 text-[11px] font-bold text-[#51615a]">
                <span className="size-2 rounded-full bg-[#52a980]" />
                Inscripciones 2027-1 abiertas
              </div>
              <h1 className="max-w-xl text-[45px] font-extrabold leading-[1.04] tracking-[-.055em] text-[#1d2b25] sm:text-[62px]">
                Aprende algo que transforme tu camino.
              </h1>
              <p className="mt-6 max-w-lg text-[16px] leading-7 text-[#67756f]">
                Cursos prácticos, profesores expertos y una comunidad que te acompaña. Descubre
                nuevas habilidades a tu ritmo y conviértelas en oportunidades reales.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <button
                  onClick={() => navigate("catalog")}
                  className="flex items-center gap-2 rounded-xl bg-[#6658d9] px-5 py-3.5 text-[13px] font-bold text-white shadow-[0_10px_25px_rgba(102,88,217,.25)] transition hover:-translate-y-0.5"
                >
                  Explorar cursos <Icon name="chevron" size={15} />
                </button>
                <a
                  href="#como-funciona"
                  className="rounded-xl border border-[#d7dcd9] bg-white px-5 py-3.5 text-[13px] font-bold text-[#4e5c56]"
                >
                  Conoce la academia
                </a>
              </div>
              <div className="mt-10 flex items-center gap-6">
                <div className="flex -space-x-2">
                  {["AV", "JR", "SO", "LM"].map((initials, index) => (
                    <span
                      key={initials}
                      className={`grid size-8 place-items-center rounded-full border-2 border-[#f1f3ee] text-[11px] font-bold ${
                        [
                          "bg-[#e1ddff] text-[#594ec0]",
                          "bg-[#d5f2e7] text-[#267b63]",
                          "bg-[#ffe5cf] text-[#a66024]",
                          "bg-[#f9dfe2] text-[#a64b56]",
                        ][index]
                      }`}
                    >
                      {initials}
                    </span>
                  ))}
                </div>
                <p className="text-[12px] leading-4 text-[#606a65]">
                  <strong className="block text-[#33413b]">+1,200 estudiantes</strong>
                  ya aprendieron con nosotros
                </p>
              </div>
            </div>
            <div className="relative min-h-[480px] overflow-hidden lg:min-h-full">
              <img
                src="/images/siga-students.webp"
                alt="Estudiantes colaborando en un aula luminosa"
                width={1536}
                height={1024}
                decoding="async"
                fetchPriority="high"
                className="absolute inset-0 size-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-r from-[#f1f3ee] via-transparent to-transparent lg:block" />
              <div className="absolute bottom-8 left-6 rounded-2xl bg-white/90 p-4 shadow-xl backdrop-blur-md lg:bottom-12 lg:left-12">
                <div className="flex items-center gap-3">
                  <span className="grid size-10 place-items-center rounded-xl bg-[#e5f5ed] text-[#268265]">
                    <Icon name="trend" size={19} />
                  </span>
                  <div>
                    <p className="text-[12px] text-[#606964]">Satisfacción estudiantil</p>
                    <p className="mt-0.5 text-lg font-extrabold text-[#27342e]">4.9 / 5</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="border-y border-[#e7ebe8] bg-white px-5 py-8 sm:px-8">
          <div className="mx-auto grid max-w-[1100px] grid-cols-2 gap-7 text-center md:grid-cols-4">
            {[
              ["1,248", "Estudiantes activos"],
              ["48", "Cursos disponibles"],
              ["32", "Profesores expertos"],
              ["94%", "Finalización"],
            ].map(([value, label]) => (
              <div key={label}>
                <p className="text-[25px] font-extrabold tracking-[-.04em] text-[#27352f]">
                  {value}
                </p>
                <p className="mt-1 text-[11px] font-semibold text-[#606965]">
                  {label}
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="px-5 py-20 sm:px-8" id="cursos">
          <div className="mx-auto max-w-[1180px]">
            <div className="mb-10 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <div>
                <h2 className="text-[32px] font-extrabold tracking-[-.045em] text-[#202d27]">
                  Cursos destacados
                </h2>
                <p className="mt-2 max-w-lg text-[14px] leading-6 text-[#606964]">
                  Programas creados para aplicar lo aprendido desde la primera clase.
                </p>
              </div>
              <button
                onClick={() => navigate("catalog")}
                className="flex items-center gap-1 text-[13px] font-bold text-[#5e52cb]"
              >
                Ver todos los cursos <Icon name="chevron" size={15} />
              </button>
            </div>
            <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
              {publicCourses.slice(0, 3).map((course) => (
                <CourseCard key={course.title} course={course} onEnroll={() => navigate("login")} />
              ))}
            </div>
          </div>
        </section>

        <section id="como-funciona" className="bg-[#f1f3ee] px-5 py-20 sm:px-8">
          <div className="mx-auto max-w-[1120px]">
            <div className="mx-auto mb-12 max-w-xl text-center">
              <h2 className="text-[32px] font-extrabold tracking-[-.045em] text-[#202d27]">
                Tu próxima habilidad en tres pasos
              </h2>
            </div>
            <div className="grid gap-5 md:grid-cols-3">
              {[
                [
                  "01",
                  "Encuentra tu curso",
                  "Explora por área, horario o modalidad y encuentra la opción que mejor se adapte a ti.",
                  "search",
                ],
                [
                  "02",
                  "Aparta tu lugar",
                  "Reserva tu cupo de forma segura y completa el pago en línea o directamente en caja.",
                  "calendar",
                ],
                [
                  "03",
                  "Comienza a aprender",
                  "Accede a tus horarios, materiales y seguimiento desde un solo lugar.",
                  "trend",
                ],
              ].map(([number, title, text, icon]) => (
                <article
                  key={number}
                  className="relative overflow-hidden rounded-2xl border border-[#e0e4df] bg-white p-7"
                >
                  <span className="absolute right-5 top-3 text-[52px] font-extrabold tracking-[-.08em] text-[#edf0ed]">
                    {number}
                  </span>
                  <div className="relative grid size-11 place-items-center rounded-xl bg-[#eeecff] text-[#5e52cb]">
                    <Icon name={icon as IconName} size={20} />
                  </div>
                  <h3 className="relative mt-7 text-[16px] font-extrabold text-[#27342e]">
                    {title}
                  </h3>
                  <p className="relative mt-3 text-[13px] leading-6 text-[#606964]">{text}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section
          id="nosotros"
          className="overflow-hidden bg-[#6658d9] px-5 py-20 text-white sm:px-8"
        >
          <div className="relative mx-auto max-w-[1100px] text-center">
            <div className="absolute -left-32 -top-40 size-80 rounded-full border-[60px] border-white/5" />
            <div className="relative mx-auto max-w-2xl">
              <blockquote className="text-[27px] font-bold leading-[1.45] tracking-[-.035em] sm:text-[34px]">
                “No solo aprendí nuevas herramientas. Encontré la confianza para cambiar el rumbo de
                mi carrera.”
              </blockquote>
              <div className="mt-8">
                <p className="text-[14px] font-bold">Andrea Salgado</p>
                <p className="mt-1 text-[12px] text-white/90">Egresada de Marketing Digital</p>
              </div>
            </div>
          </div>
        </section>

        <section className="px-5 py-20 sm:px-8">
          <div className="mx-auto flex max-w-[1120px] flex-col items-center justify-between gap-8 rounded-[28px] bg-[#e8f4ee] px-7 py-12 md:flex-row md:px-12">
            <div>
              <h2 className="text-[28px] font-extrabold tracking-[-.04em] text-[#20332b]">
                ¿Listo para comenzar?
              </h2>
              <p className="mt-2 text-[14px] text-[#5a6b64]">
                Tu lugar en el próximo curso está a unos clics.
              </p>
            </div>
            <button
              onClick={() => navigate("catalog")}
              className="shrink-0 rounded-xl bg-[#203e35] px-6 py-3.5 text-[13px] font-bold text-white"
            >
              Descubrir cursos
            </button>
          </div>
        </section>
      </main>
      <PublicFooter navigate={navigate} />
    </div>
  );
}

function CatalogPage({ navigate }: { navigate: (page: Page) => void }) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("Todos");
  const categories = ["Todos", "Idiomas", "Tecnología", "Negocios", "Artes", "Bienestar"];
  const results = publicCourses.filter(
    (course) =>
      (category === "Todos" || course.category === category) &&
      `${course.title} ${course.teacher}`.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="min-h-screen bg-[#f8faf8]">
      <PublicHeader page="catalog" navigate={navigate} />
      <main>
        <section className="bg-[#223a31] px-5 py-16 text-white sm:px-8">
          <div className="mx-auto max-w-[1180px]">
            <h1 className="max-w-2xl text-[38px] font-extrabold tracking-[-.05em] sm:text-[50px]">
              Encuentra lo próximo que quieres aprender.
            </h1>
            <p className="mt-4 max-w-xl text-[14px] leading-6 text-white/70">
              Cursos presenciales y experiencias prácticas guiadas por especialistas en su campo.
            </p>
            <div className="relative mt-8 max-w-xl">
              <span className="absolute left-4 top-1/2 -translate-y-1/2 text-[#5f6a65]">
                <Icon name="search" size={18} />
              </span>
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="¿Qué te gustaría aprender?"
                className="w-full rounded-2xl bg-white py-4 pl-12 pr-4 text-[13px] text-[#26332e] outline-none focus:ring-4 focus:ring-[#8bd0b4]/50 placeholder:text-[#606a65]"
              />
            </div>
          </div>
        </section>
        <section className="px-5 py-12 sm:px-8">
          <div className="mx-auto max-w-[1180px]">
            <div className="mb-9 flex flex-wrap gap-2">
              {categories.map((item) => (
                <button
                  key={item}
                  onClick={() => setCategory(item)}
                  className={`rounded-full px-4 py-2.5 text-[12px] font-bold transition ${
                    category === item
                      ? "bg-[#6658d9] text-white"
                      : "border border-[#e0e5e2] bg-white text-[#69756f] hover:border-[#bdb6ec]"
                  }`}
                >
                  {item}
                </button>
              ))}
            </div>
            <div className="mb-5 flex items-center justify-between">
              <p className="text-[13px] font-bold text-[#65716c]">
                {results.length} cursos encontrados
              </p>
              <select className="rounded-lg border border-[#e0e5e2] bg-white px-3 py-2 text-[12px] font-semibold text-[#68746e] outline-none">
                <option>Más populares</option>
                <option>Precio: menor a mayor</option>
                <option>Próximos a iniciar</option>
              </select>
            </div>
            {results.length ? (
              <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {results.map((course) => (
                  <CourseCard
                    key={course.title}
                    course={course}
                    onEnroll={() => navigate("login")}
                  />
                ))}
              </div>
            ) : (
              <div className="rounded-2xl border border-[#e2e7e4] bg-white py-20 text-center">
                <p className="text-[15px] font-bold text-[#46534d]">
                  No encontramos cursos con esos criterios
                </p>
                <button
                  onClick={() => {
                    setSearch("");
                    setCategory("Todos");
                  }}
                  className="mt-3 text-[12px] font-bold text-[#6257d9]"
                >
                  Limpiar filtros
                </button>
              </div>
            )}
          </div>
        </section>
      </main>
      <PublicFooter navigate={navigate} />
    </div>
  );
}

function LoginPage({ navigate }: { navigate: (page: Page) => void }) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="grid min-h-screen bg-[#f6f8f7] lg:grid-cols-[1fr_1.05fr]">
      <div className="flex min-h-screen flex-col px-5 py-7 sm:px-12 lg:px-16">
        <button onClick={() => navigate("home")} className="w-fit" aria-label="Volver al inicio">
          <Brand />
        </button>
        <div className="my-auto w-full max-w-md self-center py-12">
          <h1 className="text-[34px] font-extrabold tracking-[-.045em] text-[#202d27]">
            Inicia sesión en SIGA
          </h1>
          <p className="mt-3 text-[14px] leading-6 text-[#616965]">
            Consulta tus cursos, pagos y avances desde un solo lugar.
          </p>
          <form
            className="mt-8 space-y-4"
            onSubmit={(event) => {
              event.preventDefault();
              navigate("dashboard");
            }}
          >
            <label className="block">
              <span className="mb-2 block text-[12px] font-bold text-[#505d57]">
                Correo electrónico
              </span>
              <input
                required
                type="email"
                defaultValue="laura@academiahorizonte.mx"
                className="w-full rounded-xl border border-[#dce2df] bg-white px-4 py-3.5 text-[13px] outline-none transition focus:border-[#6658d9] focus:ring-4 focus:ring-[#6658d9]/8"
              />
            </label>
            <label className="block">
              <div className="mb-2 flex justify-between">
                <span className="text-[12px] font-bold text-[#505d57]">Contraseña</span>
                <button type="button" className="text-[11px] font-bold text-[#6257d9]">
                  ¿La olvidaste?
                </button>
              </div>
              <div className="relative">
                <input
                  required
                  type={visible ? "text" : "password"}
                  defaultValue="demostracion"
                  className="w-full rounded-xl border border-[#dce2df] bg-white px-4 py-3.5 pr-16 text-[13px] outline-none transition focus:border-[#6658d9] focus:ring-4 focus:ring-[#6658d9]/8"
                />
                <button
                  type="button"
                  onClick={() => setVisible(!visible)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-[11px] font-bold text-[#5f6965]"
                >
                  {visible ? "Ocultar" : "Mostrar"}
                </button>
              </div>
            </label>
            <label className="flex items-center gap-2 py-1 text-[12px] text-[#66726c]">
              <input type="checkbox" className="accent-[#6658d9]" />
              Mantener mi sesión iniciada
            </label>
            <button
              type="submit"
              className="w-full rounded-xl bg-[#6658d9] py-3.5 text-[13px] font-bold text-white shadow-[0_9px_22px_rgba(102,88,217,.22)]"
            >
              Iniciar sesión
            </button>
          </form>
          <div className="my-6 flex items-center gap-3">
            <span className="h-px flex-1 bg-[#e0e5e2]" />
            <span className="text-[11px] text-[#606964]">o continúa con</span>
            <span className="h-px flex-1 bg-[#e0e5e2]" />
          </div>
          <button
            onClick={() => navigate("dashboard")}
            className="w-full rounded-xl border border-[#dde2df] bg-white py-3.5 text-[13px] font-bold text-[#4f5c56]"
          >
            Acceder a la demostración
          </button>
          <p className="mt-7 text-center text-[12px] text-[#606965]">
            ¿Aún no eres alumno?{" "}
            <button onClick={() => navigate("catalog")} className="font-bold text-[#6257d9]">
              Explora nuestros cursos
            </button>
          </p>
        </div>
        <p className="text-center text-[11px] text-[#5f6965]">
          Al continuar aceptas los términos y el aviso de privacidad.
        </p>
      </div>
      <div className="relative hidden overflow-hidden bg-[#223a31] lg:block">
        <img
          src="/images/siga-students.webp"
          alt="Comunidad de estudiantes de  "
          loading="lazy"
          decoding="async"
          className="absolute inset-0 size-full object-cover opacity-70 mix-blend-luminosity"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#14271f] via-[#203d32]/40 to-[#6658d9]/20" />
        <div className="absolute bottom-14 left-14 right-14 text-white">
          <blockquote className="max-w-xl text-[27px] font-bold leading-[1.4] tracking-[-.035em]">
            “Aprender es el primer paso para transformar lo que sigue.”
          </blockquote>
          <p className="mt-5 text-[12px] font-bold text-white/68">
             
          </p>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const getPage = (): Page => {
    const value = window.location.hash.replace("#/", "");
    return ["home", "catalog", "login", "dashboard"].includes(value) ? (value as Page) : "home";
  };
  const [page, setPage] = useState<Page>(getPage);

  useEffect(() => {
    const onHashChange = () => setPage(getPage());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  const navigate = (nextPage: Page) => {
    window.location.hash = `/${nextPage}`;
    setPage(nextPage);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  if (page === "dashboard") {
    return <Dashboard onExit={() => navigate("home")} />;
  }
  if (page === "catalog") {
    return <CatalogPage navigate={navigate} />;
  }
  if (page === "login") {
    return <LoginPage navigate={navigate} />;
  }
  return <HomePage navigate={navigate} />;
}
