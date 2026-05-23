"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BriefcaseBusiness, FileText, UserRound } from "lucide-react";

const NAV_ITEMS = [
  {
    href: "/library",
    label: "Applications",
    icon: BriefcaseBusiness
  },
  {
    href: "/resume",
    label: "Resume Studio",
    icon: FileText
  },
  {
    href: "/settings/profile",
    label: "Profile",
    icon: UserRound
  }
];

export function AppNav() {
  const pathname = usePathname();
  const isResumeRoute = pathname.startsWith("/resume");
  const collapsed = isResumeRoute;

  return (
    <aside className={`app-nav ${collapsed ? "resume-collapsed" : ""}`}>
      <Link href="/library" className="brand-mark">
        <span className="brand-symbol" aria-hidden>
          <svg viewBox="0 0 48 48" role="img">
            <path className="logo-frame" d="M9 9h30v30H9z" />
            <path className="logo-route primary" d="M14 31h8l5-14h8" />
            <path className="logo-route" d="M14 17h9l5 14h6" />
            <circle className="logo-node primary" cx="22" cy="31" r="2.6" />
            <circle className="logo-node" cx="27" cy="17" r="2.6" />
            <circle className="logo-node" cx="35" cy="31" r="2.6" />
          </svg>
        </span>
        <span className="brand-copy">
          <strong>Career Signal OS</strong>
          <span className="brand-eyebrow">Private career intelligence</span>
        </span>
      </Link>
      <nav className="nav-stack" aria-label="Primary">
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`nav-link ${active ? "active" : ""}`}
              title={collapsed ? item.label : undefined}
              aria-label={item.label}
            >
              <span className="nav-icon" aria-hidden>
                <Icon size={18} strokeWidth={2} />
              </span>
              <span className="nav-label">{item.label}</span>
            </Link>
          );
        })}
      </nav>
      {!collapsed ? (
        <div className="nav-note">
          <p>Turn career signals into a focused local opportunity queue.</p>
        </div>
      ) : null}
    </aside>
  );
}
