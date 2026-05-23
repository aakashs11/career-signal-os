import Link from "next/link";
import { ReactNode } from "react";

export function Badge({
  children,
  tone = "neutral"
}: {
  children: ReactNode;
  tone?: "neutral" | "positive" | "warning" | "negative" | "info";
}) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export function SectionIntro({
  eyebrow,
  title,
  copy,
  actions
}: {
  eyebrow?: string;
  title: string;
  copy?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="section-intro">
      <div>
        {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
        <h1>{title}</h1>
        {copy ? <p className="section-copy">{copy}</p> : null}
      </div>
      {actions ? <div className="section-actions">{actions}</div> : null}
    </div>
  );
}

export function ExternalJobLink({ href, label = "Open original job" }: { href: string; label?: string }) {
  return (
    <a className="external-link" href={href} target="_blank" rel="noopener noreferrer">
      {label}
    </a>
  );
}

export function InlineLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className="inline-link">
      {children}
    </Link>
  );
}
