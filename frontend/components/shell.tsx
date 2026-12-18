"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  BookOpen,
  Bot,
  Calculator,
  ChartNoAxesCombined,
  Columns2,
  FlaskConical,
  LayoutDashboard,
  Menu,
  Moon,
  PanelLeft,
  ShieldPlus,
  SlidersHorizontal,
  CodeXml,
  ChevronRight,
  Sun,
  X,
} from "lucide-react";
import { base, useRead, demo, cardPath } from "@/lib/api";
const routes = [
  ["/", "Overview", LayoutDashboard],
  ["/predict", "Predict", Calculator],
  ["/simulator", "Simulator", SlidersHorizontal],
  ["/compare", "Compare", Columns2],
  ["/analytics", "Analytics", ChartNoAxesCombined],
  ["/model-lab", "Model Lab", FlaskConical],
  ["/monitoring", "Monitoring", Activity],
  ["/assistant", "Assistant", Bot],
] as const;
export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname().replace(/\/$/, "") || "/";
  const [collapsed, toggle] = useState(false);
  const [dark, theme] = useState(false);
  const drawer = useRef<HTMLDialogElement>(null);
  const { data, error, refresh } = useRead<{ version: string }>("/ready");
  useEffect(() => {
    theme(document.documentElement.dataset.theme === "dark");
    if (demo) return;
    const id = setInterval(refresh, 60000);
    return () => clearInterval(id);
  }, [refresh]);
  useEffect(() => {
    drawer.current?.close();
    document.title =
      "InsureIQ · " + (routes.find((r) => r[0] === path)?.[1] || "Dashboard");
  }, [path]);
  const sidebar = (
    <>
      <Link href="/" className="brand" aria-label="InsureIQ home">
        <span>
          <ShieldPlus size={24} />
        </span>
        Insure<span className="iq">IQ</span>
      </Link>
      <nav aria-label="Main">
        {routes.map(([href, name, Icon], i) => (
          <div key={href}>
            {(i === 0 || i === 3) && (
              <div className="navLabel">
                {i === 0 ? "Workspace" : "Insights"}
              </div>
            )}
            <Link
              href={href}
              onClick={() => drawer.current?.close()}
              aria-label={name}
              title={name}
              aria-current={path === href ? "page" : undefined}
            >
              <Icon size={19} />
              <span>{name}</span>
            </Link>
          </div>
        ))}
      </nav>
      <div className="sideFoot">
        <a
          aria-label="GitHub repository"
          title="GitHub repository"
          href="https://github.com/LegendaryAkshat/InsureIQ"
          target="_blank"
          rel="noreferrer"
        >
          <CodeXml size={18} />
          <span>GitHub</span>
          <ArrowUpRight size={15} className="ml-auto" />
        </a>
        <a
          aria-label={demo ? "Model card" : "API docs"}
          title={demo ? "Model card" : "API docs"}
          href={demo ? cardPath : base + "/docs"}
          target="_blank"
          rel="noreferrer"
        >
          <BookOpen size={18} />
          <span>{demo ? "Model card" : "API docs"}</span>
          <ArrowUpRight size={15} className="ml-auto" />
        </a>
        <div className="model">
          <div className="chipIcon">
            <FlaskConical size={18} />
          </div>
          <div>
            <strong>XGBoost · v1</strong>
            <small>Educational model</small>
          </div>
        </div>
      </div>
    </>
  );
  return (
    <div className={collapsed ? "shell collapsed" : "shell"}>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <aside>{sidebar}</aside>
      <dialog ref={drawer} aria-label="Navigation">
        <button
          className="icon close"
          aria-label="Close navigation"
          onClick={() => drawer.current?.close()}
        >
          <X />
        </button>
        {sidebar}
      </dialog>
      <div className="workspace">
        <header>
          <button
            className="icon desktop"
            aria-label="Toggle sidebar"
            aria-expanded={!collapsed}
            onClick={() => toggle(!collapsed)}
          >
            <PanelLeft size={18} />
          </button>
          <button
            className="icon mobile"
            aria-label="Open navigation"
            onClick={() => drawer.current?.showModal()}
          >
            <Menu size={22} />
          </button>
          <span className="crumb">
            InsureIQ <ChevronRight size={14} />
          </span>
          <strong>{routes.find((r) => r[0] === path)?.[1]}</strong>
          <button
            className={"status " + (error ? "offline" : "")}
            onClick={refresh}
            disabled={demo}
            title={
              demo
                ? "Predict and Compare run on this device"
                : "Refresh API status"
            }
          >
            <i />
            {demo
              ? "On-device model"
              : error
                ? "API offline"
                : data
                  ? "API online"
                  : "Checking API"}
          </button>
          <button
            className="icon"
            aria-label={dark ? "Light mode" : "Dark mode"}
            onClick={() => {
              const next = dark ? "light" : "dark";
              theme(!dark);
              document.documentElement.dataset.theme = next;
              try {
                localStorage.setItem("theme", next);
              } catch {}
            }}
          >
            {dark ? <Sun size={19} /> : <Moon size={19} />}
          </button>
        </header>
        <main id="main">
          {children}
          <footer>
            Educational estimates of US medical charges. No insurance quotes or
            medical advice.
          </footer>
        </main>
      </div>
    </div>
  );
}
