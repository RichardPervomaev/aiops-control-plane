import React, { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Activity,
  ShieldCheck,
  Wrench,
  CheckCircle2,
  Server,
  Brain,
  ChevronRight,
  Search,
  Filter,
  Bell,
  Gauge,
  LineChart,
  FileText,
  Link as LinkIcon,
  Settings,
  Database,
  Shield,
  Workflow,
  Sparkles,
} from "lucide-react";

const dict = {
  ru: {
    portal: "AIOps Portal",
    subtitle: "Автономное управление инцидентами",
    topSubtitle: "Live incident analysis, remediation and audit",
    overview: "Обзор",
    onboarding: "Подключение",
    incidents: "Инциденты",
    services: "Сервисы",
    remediation: "Автовосстановление",
    integrations: "Интеграции",
    security: "Безопасность",
    incidentDetail: "Последний инцидент",
    language: "Язык",
    metrics: "Метрики",
    policies: "Политики",
    pilotStatus: "Статус пилота",
    pilotText: "Портал показывает live данные из aiops-api, а не только mock-данные.",
    clusters: "Подключённые кластеры",
    monitored: "Сервисов под мониторингом",
    active: "Активные инциденты",
    critical: "Critical / High",
    autoToday: "Автодействия",
    success: "Успешные remediation",
    activeIncidents: "Последние инциденты",
    actionsFeed: "История remediation",
    systemHealth: "Состояние системы",
    viewAll: "Показать всё",
    openGrafana: "Открыть в Grafana",
    openAudit: "Открыть аудит",
    onboardingWizard: "Мастер подключения",
    servicesTitle: "Живое состояние сервисов",
    incidentsTitle: "История инцидентов",
    remediationTitle: "История remediation",
    integrationsTitle: "Интеграции и политики",
    securityTitle: "Безопасность и доступ",
    loading: "Загрузка live данных...",
    refresh: "Обновить",
    noData: "Нет данных",
  },
  en: {
    portal: "AIOps Portal",
    subtitle: "Autonomous Incident Control",
    topSubtitle: "Live incident analysis, remediation and audit",
    overview: "Overview",
    onboarding: "Onboarding",
    incidents: "Incidents",
    services: "Services",
    remediation: "Remediation",
    integrations: "Integrations",
    security: "Security",
    incidentDetail: "Latest Incident",
    language: "Language",
    metrics: "Metrics",
    policies: "Policies",
    pilotStatus: "Pilot status",
    pilotText: "The portal now shows live data from aiops-api, not only mock data.",
    clusters: "Clusters Connected",
    monitored: "Services Monitored",
    active: "Active Incidents",
    critical: "Critical / High",
    autoToday: "Auto Actions",
    success: "Successful Remediations",
    activeIncidents: "Recent Incidents",
    actionsFeed: "Remediation History",
    systemHealth: "System Health",
    viewAll: "View all",
    openGrafana: "Open in Grafana",
    openAudit: "Open Audit",
    onboardingWizard: "Onboarding Wizard",
    servicesTitle: "Live Service State",
    incidentsTitle: "Incident History",
    remediationTitle: "Remediation History",
    integrationsTitle: "Integrations & Policies",
    securityTitle: "Security & Access",
    loading: "Loading live data...",
    refresh: "Refresh",
    noData: "No data",
  },
};

function Badge({ children, className = "" }) {
  return <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${className}`}>{children}</span>;
}

function SectionTitle({ title, right }) {
  return (
    <div className="flex items-center justify-between mb-4 gap-3">
      <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
      {right}
    </div>
  );
}

function KpiCard({ icon: Icon, label, value, sub }) {
  return (
    <div className="bg-white rounded-3xl p-5 shadow-sm border border-slate-200">
      <div className="flex items-center justify-between">
        <div className="text-sm text-slate-500">{label}</div>
        <div className="p-2 rounded-2xl bg-slate-100 text-slate-700">
          <Icon size={18} />
        </div>
      </div>
      <div className="mt-3 text-3xl font-semibold text-slate-900">{value}</div>
      <div className="mt-1 text-xs text-slate-500">{sub}</div>
    </div>
  );
}

export default function AIOpsPortal() {
  const [lang, setLang] = useState("ru");
  const [page, setPage] = useState("overview");
  const [state, setState] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorText, setErrorText] = useState("");

  const t = dict[lang];

  const severityStyles = {
    critical: "bg-red-100 text-red-700 border-red-200",
    high: "bg-orange-100 text-orange-700 border-orange-200",
    medium: "bg-amber-100 text-amber-700 border-amber-200",
    low: "bg-emerald-100 text-emerald-700 border-emerald-200",
  };

  const statusStyles = {
    firing: "bg-red-100 text-red-700",
    improved: "bg-emerald-100 text-emerald-700",
    failed: "bg-red-100 text-red-700",
    executed: "bg-blue-100 text-blue-700",
    skipped: "bg-slate-100 text-slate-700",
    "not-run": "bg-slate-100 text-slate-700",
    healthy: "bg-emerald-100 text-emerald-700",
    degraded: "bg-amber-100 text-amber-700",
    incident: "bg-red-100 text-red-700",
    up: "bg-emerald-100 text-emerald-700",
    Down: "bg-red-100 text-red-700",
    Healthy: "bg-emerald-100 text-emerald-700",
  };

  async function loadState() {
    try {
      setErrorText("");
      const r = await fetch("/api/aiops/portal/state");
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const data = await r.json();
      setState(data);
    } catch (e) {
      setErrorText(String(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadState();
    const id = setInterval(loadState, 5000);
    return () => clearInterval(id);
  }, []);

  const titleMap = useMemo(
    () => ({
      overview: t.overview,
      onboarding: t.onboarding,
      incidents: t.incidents,
      services: t.services,
      remediation: t.remediation,
      integrations: t.integrations,
      security: t.security,
      incident: t.incidentDetail,
    }),
    [t]
  );

  function SidebarItem({ id, icon: Icon, label }) {
    const active = page === id;
    return (
      <button
        onClick={() => setPage(id)}
        className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-2xl text-sm transition ${
          active ? "bg-slate-900 text-white shadow" : "text-slate-700 hover:bg-slate-100"
        }`}
      >
        <Icon size={18} />
        <span>{label}</span>
      </button>
    );
  }

  function TopKpis() {
    const k = state?.kpis || {};
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6 gap-4">
        <KpiCard icon={Database} label={t.clusters} value={k.clusters ?? 0} sub="kind / demo cluster" />
        <KpiCard icon={Server} label={t.monitored} value={k.services ?? 0} sub="Live backend data" />
        <KpiCard icon={AlertTriangle} label={t.active} value={k.activeIncidents ?? 0} sub="From incident history" />
        <KpiCard icon={Bell} label={t.critical} value={k.criticalHigh ?? 0} sub="Critical + High" />
        <KpiCard icon={Wrench} label={t.autoToday} value={k.autoActions ?? 0} sub="Executed remediations" />
        <KpiCard icon={ShieldCheck} label={t.success} value={k.successful ?? 0} sub="Validated as improved" />
      </div>
    );
  }

  function OverviewPage() {
    const incidents = state?.incidents || [];
    const remediations = state?.remediations || [];
    const health = state?.health || {};

    return (
      <div className="space-y-6">
        <TopKpis />

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
            <SectionTitle title={t.activeIncidents} right={<button onClick={loadState} className="text-sm text-slate-600 hover:text-slate-900">{t.refresh}</button>} />
            <div className="space-y-4">
              {(incidents.length ? incidents : []).slice(0, 5).map((inc, idx) => {
                const sev = inc.ml_decision?.severity_label || "low";
                const n = inc.normalized_incident || {};
                return (
                  <button
                    key={`${inc.alert_name}-${idx}`}
                    onClick={() => setPage("incident")}
                    className="w-full text-left rounded-2xl border border-slate-200 p-4 hover:border-slate-300 hover:bg-slate-50 transition"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <div className="font-medium text-slate-900">{inc.service}</div>
                          <Badge className={`${severityStyles[sev] || severityStyles.low} border`}>{sev}</Badge>
                          <Badge className={statusStyles[inc.status] || "bg-slate-100 text-slate-700"}>{inc.status}</Badge>
                        </div>
                        <div className="mt-1 text-sm text-slate-600">
                          {n.fault_type || "unknown"} · confidence {(inc.ml_decision?.confidence ?? 0).toFixed(2)}
                        </div>
                      </div>
                      <div className="text-sm text-slate-600 flex items-center gap-2">
                        <ChevronRight size={16} />
                      </div>
                    </div>
                    <div className="mt-3 text-sm text-slate-700">{inc.alert_name}</div>
                  </button>
                );
              })}
              {!incidents.length && <div className="text-sm text-slate-500">{t.noData}</div>}
            </div>
          </div>

          <div className="space-y-6">
            <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
              <SectionTitle title={t.actionsFeed} />
              <div className="space-y-4">
                {remediations.slice(0, 5).map((item, idx) => (
                  <div key={idx} className="border-l-2 border-slate-200 pl-4">
                    <div className="text-xs text-slate-500">{new Date((item.ts || 0) * 1000).toLocaleString()}</div>
                    <div className="text-sm font-medium text-slate-900 mt-1">{item.alert_name}</div>
                    <div className="text-sm text-slate-600 mt-1">
                      {(item.autonomous_action || "none")} → {(item.validation_status || item.execution_status || "unknown")}
                    </div>
                  </div>
                ))}
                {!remediations.length && <div className="text-sm text-slate-500">{t.noData}</div>}
              </div>
            </div>

            <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
              <SectionTitle title={t.systemHealth} />
              <div className="space-y-3 text-sm">
                {Object.entries(health).map(([name, value]) => (
                  <div key={name} className="flex items-center justify-between">
                    <span className="text-slate-700">{name}</span>
                    <Badge className={value?.up ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}>
                      {value?.up ? "up" : "down"}
                    </Badge>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  function OnboardingPage() {
    return (
      <div className="space-y-6">
        <TopKpis />
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
          <SectionTitle title={t.onboardingWizard} />
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {[
              ["1", "Cluster connected"],
              ["2", "Services discovered"],
              ["3", "Prometheus + Grafana attached"],
              ["4", "Policies / remediation enabled"],
            ].map(([step, text]) => (
              <div key={step} className="rounded-2xl border border-slate-200 p-4 bg-slate-50">
                <div className="text-xs text-slate-500">Step {step}</div>
                <div className="mt-2 font-medium text-slate-900">{text}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  function ServicesPage() {
    const services = state?.servicesState || [];
    return (
      <div className="space-y-6">
        <TopKpis />
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
          <SectionTitle
            title={t.servicesTitle}
            right={
              <div className="flex gap-2">
                <button className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 px-3 py-2 text-sm text-slate-700">
                  <Search size={16} /> Search
                </button>
                <button className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 px-3 py-2 text-sm text-slate-700">
                  <Filter size={16} /> Filters
                </button>
              </div>
            }
          />
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-200">
                  <th className="py-3 pr-4">Service</th>
                  <th className="py-3 pr-4">Namespace</th>
                  <th className="py-3 pr-4">Team</th>
                  <th className="py-3 pr-4">Health</th>
                  <th className="py-3 pr-4">Risk</th>
                  <th className="py-3 pr-4">Auto-remediation</th>
                  <th className="py-3 pr-4">Last Action</th>
                </tr>
              </thead>
              <tbody>
                {services.map((svc) => (
                  <tr key={svc.name} className="border-b border-slate-100">
                    <td className="py-4 pr-4 font-medium text-slate-900">{svc.name}</td>
                    <td className="py-4 pr-4 text-slate-600">{svc.namespace}</td>
                    <td className="py-4 pr-4 text-slate-600">{svc.team}</td>
                    <td className="py-4 pr-4">
                      <Badge className={statusStyles[svc.health] || "bg-slate-100 text-slate-700"}>{svc.health}</Badge>
                    </td>
                    <td className="py-4 pr-4 text-slate-600">{svc.riskScore}</td>
                    <td className="py-4 pr-4 text-slate-600">{svc.autoRemediation ? "enabled" : "disabled"}</td>
                    <td className="py-4 pr-4 text-slate-600">{svc.lastAction}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!services.length && <div className="text-sm text-slate-500 mt-4">{t.noData}</div>}
        </div>
      </div>
    );
  }

  function IncidentsPage() {
    const incidents = state?.incidents || [];
    return (
      <div className="space-y-6">
        <TopKpis />
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
          <SectionTitle title={t.incidentsTitle} right={<button onClick={loadState} className="text-sm text-slate-600 hover:text-slate-900">{t.refresh}</button>} />
          <div className="space-y-4">
            {incidents.map((inc, idx) => {
              const sev = inc.ml_decision?.severity_label || "low";
              const n = inc.normalized_incident || {};
              return (
                <div key={`${inc.alert_name}-${idx}`} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <div className="font-medium text-slate-900">{inc.service}</div>
                        <Badge className={`${severityStyles[sev] || severityStyles.low} border`}>{sev}</Badge>
                        <Badge className={statusStyles[inc.status] || "bg-slate-100 text-slate-700"}>{inc.status}</Badge>
                      </div>
                      <div className="mt-2 text-sm text-slate-600">{inc.alert_name}</div>
                      <div className="mt-1 text-sm text-slate-500">
                        fault_type={n.fault_type} · confidence={(inc.ml_decision?.confidence ?? 0).toFixed(4)} · mode={inc.ml_decision?.inference_mode || "unknown"}
                      </div>
                    </div>
                    <button onClick={() => setPage("incident")} className="rounded-2xl bg-slate-900 text-white px-4 py-2 text-sm">
                      Open
                    </button>
                  </div>
                </div>
              );
            })}
            {!incidents.length && <div className="text-sm text-slate-500">{t.noData}</div>}
          </div>
        </div>
      </div>
    );
  }

  function RemediationPage() {
    const remediations = state?.remediations || [];
    const chaosSummary = state?.chaosSummary || [];
    return (
      <div className="space-y-6">
        <TopKpis />
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
          <SectionTitle title={t.remediationTitle} />
          <div className="space-y-4">
            {remediations.map((row, idx) => (
              <div key={idx} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <div className="font-medium text-slate-900">{row.alert_name}</div>
                  <Badge className={statusStyles[row.execution_status] || "bg-slate-100 text-slate-700"}>{row.execution_status}</Badge>
                  <Badge className={statusStyles[row.validation_status] || "bg-slate-100 text-slate-700"}>{row.validation_status}</Badge>
                </div>
                <div className="mt-2 text-sm text-slate-600">action: {row.autonomous_action || "none"}</div>
                <div className="mt-1 text-sm text-slate-600">reason: {row.validation_reason || "-"}</div>
                <div className="mt-1 text-sm text-slate-500">
                  before latency={row.before_metrics?.latency_p95_ms} → after latency={row.after_metrics?.latency_p95_ms}
                </div>
              </div>
            ))}
            {!remediations.length && <div className="text-sm text-slate-500">{t.noData}</div>}
          </div>

          {!!chaosSummary.length && (
            <div className="mt-8">
              <SectionTitle title="Chaos batch summary" />
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-slate-500 border-b border-slate-200">
                      <th className="py-3 pr-4">Scenario</th>
                      <th className="py-3 pr-4">Fault Type</th>
                      <th className="py-3 pr-4">Severity</th>
                      <th className="py-3 pr-4">Action</th>
                      <th className="py-3 pr-4">Validation</th>
                    </tr>
                  </thead>
                  <tbody>
                    {chaosSummary.map((row, idx) => (
                      <tr key={idx} className="border-b border-slate-100">
                        <td className="py-4 pr-4">{row.scenario}</td>
                        <td className="py-4 pr-4">{row.normalized_fault_type}</td>
                        <td className="py-4 pr-4">{row.severity}</td>
                        <td className="py-4 pr-4">{row.autonomous_action}</td>
                        <td className="py-4 pr-4">{row.validation_status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  function IntegrationsPage() {
    const integrations = state?.integrations || [];
    return (
      <div className="space-y-6">
        <TopKpis />
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
          <SectionTitle title={t.integrationsTitle} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {integrations.map((item) => (
              <div key={item.name} className="rounded-2xl border border-slate-200 p-4">
                <div className="font-medium text-slate-900">{item.name}</div>
                <div className="mt-2">
                  <Badge className={statusStyles[item.status] || "bg-slate-100 text-slate-700"}>{item.status}</Badge>
                </div>
              </div>
            ))}
          </div>
          {!integrations.length && <div className="text-sm text-slate-500">{t.noData}</div>}
        </div>
      </div>
    );
  }

  function SecurityPage() {
    return (
      <div className="space-y-6">
        <TopKpis />
        <div className="bg-white rounded-3xl p-6 border border-slate-200 shadow-sm">
          <SectionTitle title={t.securityTitle} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[
              ["RBAC", "Scoped"],
              ["Secrets", "Externalized"],
              ["Audit Trail", "Enabled"],
              ["Guardrails", "Active"],
            ].map(([name, state]) => (
              <div key={name} className="rounded-2xl border border-slate-200 p-4">
                <div className="font-medium text-slate-900">{name}</div>
                <div className="mt-2 text-sm text-slate-600">{state}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  function IncidentDetailPage() {
    const inc = state?.latestIncident;
    if (!inc) {
      return <div className="text-sm text-slate-500">{t.noData}</div>;
    }
    const sev = inc.ml_decision?.severity_label || "low";
    const n = inc.normalized_incident || {};
    return (
      <div className="space-y-6">
        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h1 className="text-2xl font-semibold text-slate-900">{inc.service}</h1>
                <Badge className={`${severityStyles[sev] || severityStyles.low} border`}>{sev}</Badge>
                <Badge className={statusStyles[inc.status] || "bg-slate-100 text-slate-700"}>{inc.status}</Badge>
              </div>
              <div className="mt-2 text-slate-600">{n.fault_type} · confidence {(inc.ml_decision?.confidence ?? 0).toFixed(4)}</div>
            </div>
            <div className="flex flex-wrap gap-2">
              <a href="http://localhost:32000" target="_blank" rel="noreferrer" className="rounded-2xl border border-slate-200 px-4 py-2 text-sm text-slate-700 inline-flex items-center gap-2">
                <LineChart size={16} /> {t.openGrafana}
              </a>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-6">
          <SectionTitle title={t.incidentDetail} />
          <div className="space-y-3 text-sm text-slate-700">
            <div>alert_name: {inc.alert_name}</div>
            <div>fault_type: {n.fault_type}</div>
            <div>severity: {inc.ml_decision?.severity_label}</div>
            <div>confidence: {(inc.ml_decision?.confidence ?? 0).toFixed(4)}</div>
            <div>recommended_action: {inc.ml_decision?.recommended_action}</div>
            <div>root_cause_hint: {inc.ml_decision?.root_cause_hint}</div>
            <div>inference_mode: {inc.ml_decision?.inference_mode}</div>
          </div>
        </div>
      </div>
    );
  }

  function renderPage() {
    switch (page) {
      case "overview":
        return <OverviewPage />;
      case "onboarding":
        return <OnboardingPage />;
      case "incidents":
        return <IncidentsPage />;
      case "services":
        return <ServicesPage />;
      case "remediation":
        return <RemediationPage />;
      case "integrations":
        return <IntegrationsPage />;
      case "security":
        return <SecurityPage />;
      case "incident":
        return <IncidentDetailPage />;
      default:
        return <OverviewPage />;
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <div className="flex">
        <aside className="w-72 min-h-screen bg-white border-r border-slate-200 p-4 hidden lg:block">
          <div className="flex items-center gap-3 px-2 py-3 mb-4">
            <div className="h-11 w-11 rounded-2xl bg-slate-900 text-white flex items-center justify-center">
              <Brain size={22} />
            </div>
            <div>
              <div className="font-semibold text-slate-900">{t.portal}</div>
              <div className="text-xs text-slate-500">{t.subtitle}</div>
            </div>
          </div>

          <div className="space-y-1">
            <SidebarItem id="overview" icon={Activity} label={t.overview} />
            <SidebarItem id="onboarding" icon={Workflow} label={t.onboarding} />
            <SidebarItem id="incidents" icon={AlertTriangle} label={t.incidents} />
            <SidebarItem id="services" icon={Server} label={t.services} />
            <SidebarItem id="remediation" icon={Wrench} label={t.remediation} />
            <SidebarItem id="integrations" icon={LinkIcon} label={t.integrations} />
            <SidebarItem id="security" icon={Shield} label={t.security} />
            <SidebarItem id="incident" icon={FileText} label={t.incidentDetail} />
          </div>

          <div className="mt-8 rounded-3xl bg-slate-50 border border-slate-200 p-4">
            <div className="text-sm font-medium text-slate-900">{t.pilotStatus}</div>
            <div className="mt-2 text-sm text-slate-600">{t.pilotText}</div>
          </div>
        </aside>

        <main className="flex-1 min-w-0">
          <header className="sticky top-0 z-10 bg-slate-100/90 backdrop-blur border-b border-slate-200">
            <div className="px-4 md:px-8 py-4 flex items-center justify-between gap-4">
              <div>
                <div className="text-2xl font-semibold text-slate-900">{titleMap[page]}</div>
                <div className="text-sm text-slate-500">{t.topSubtitle}</div>
              </div>

              <div className="flex items-center gap-2 flex-wrap">
                <div className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700">
                  <Sparkles size={16} />
                  <span>{t.language}</span>
                  <button onClick={() => setLang("ru")} className={`px-2 py-1 rounded-xl ${lang === "ru" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700"}`}>RU</button>
                  <button onClick={() => setLang("en")} className={`px-2 py-1 rounded-xl ${lang === "en" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700"}`}>EN</button>
                </div>

                <button onClick={loadState} className="rounded-2xl border border-slate-200 bg-white px-4 py-2 text-sm text-slate-700 inline-flex items-center gap-2">
                  <Gauge size={16} /> {t.refresh}
                </button>
                <button className="rounded-2xl border border-slate-200 bg-white px-4 py-2 text-sm text-slate-700 inline-flex items-center gap-2">
                  <Settings size={16} /> {t.policies}
                </button>
              </div>
            </div>
          </header>

          <div className="px-4 md:px-8 py-6">
            {loading && <div className="text-sm text-slate-500">{t.loading}</div>}
            {!loading && errorText && (
              <div className="mb-4 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                {errorText}
              </div>
            )}
            {!loading && renderPage()}
          </div>
        </main>
      </div>
    </div>
  );
}
