import { createHash } from "crypto";
import { mkdir, readFile, readdir, stat, writeFile } from "fs/promises";
import path from "path";
import { spawnSync } from "child_process";
import YAML from "yaml";

export type TemplateStyle = "professional" | "classic" | "jake_new";
export type SyncStatus = "synced" | "pending" | "failed" | "not_attempted";

interface SidecarEntry {
  display_name?: string;
  template_style?: TemplateStyle;
  linked_opportunity_id?: string | null;
  latest_pdf_path?: string | null;
  file_hash?: string;
  updated_at?: string;
  last_sync_status?: SyncStatus;
  sync_error?: string | null;
}

interface SidecarData {
  version: 1;
  items: Record<string, SidecarEntry>;
}

interface ResumeRecord {
  id: string;
  canonicalPath: string;
  displayName: string;
  linkedOpportunityId: string | null;
  templateStyle: TemplateStyle;
  latestPdfPath: string | null;
  fileHash: string;
  isArchived: boolean;
  updatedAt: string;
  lastSyncStatus: SyncStatus;
  syncError: string | null;
}

export interface ResumeDocumentIndexRead {
  id: string;
  display_name: string;
  canonical_path: string;
  linked_opportunity_id: string | null;
  template_style: TemplateStyle;
  latest_pdf_path: string | null;
  file_hash: string;
  is_archived: boolean;
  updated_at: string;
  last_sync_status: SyncStatus;
  sync_error: string | null;
}

export interface ResumeDocumentRead extends ResumeDocumentIndexRead {
  content: Record<string, unknown>;
}

export interface ResumeGenerateResult {
  resume_id: string;
  generated: boolean;
  latest_pdf_path: string | null;
  pdf_url: string | null;
  tex_source: string;
  log_excerpt: string;
}

export interface DuplicatePayload {
  display_name: string;
  content: Record<string, unknown>;
  template_style?: TemplateStyle;
  linked_opportunity_id?: string | null;
}

export interface UpdatePayload {
  display_name?: string | null;
  template_style?: TemplateStyle | null;
  linked_opportunity_id?: string | null;
  content: Record<string, unknown>;
}

const SECTION_OPTIONS = ["summary", "skills", "education", "experience", "earlier_experience", "projects"];
const TEMPLATE_STYLES: TemplateStyle[] = ["professional", "classic", "jake_new"];

function workspaceRoot(): string {
  return path.resolve(/* turbopackIgnore: true */ process.cwd(), "..", "..");
}

function resumeLibraryRoot(): string {
  return process.env.RESUME_LIBRARY_ROOT ?? path.join(workspaceRoot(), ".local", "resume-library");
}

function resumeDataRoot(): string {
  return process.env.RESUME_DATA_ROOT ?? path.join(resumeLibraryRoot(), "data");
}

function resumeOutputRoot(): string {
  return process.env.RESUME_OUTPUT_ROOT ?? path.join(resumeLibraryRoot(), "output");
}

function sidecarPath(): string {
  return path.join(workspaceRoot(), ".local", "resume-studio-index.json");
}

function idFromPath(canonicalPath: string): string {
  return createHash("sha1").update(canonicalPath).digest("hex").slice(0, 16);
}

function sanitizeFileName(displayName: string): string {
  const compact = displayName.trim().replace(/\s+/g, "_");
  const safe = compact.replace(/[^A-Za-z0-9._-]/g, "");
  const withExt = safe.endsWith(".yaml") || safe.endsWith(".yml") ? safe : `${safe}.yaml`;
  return withExt || "resume.yaml";
}

function titleFromStem(stem: string): string {
  return stem
    .replace(/[_-]+/g, " ")
    .trim()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function normalizeTemplateStyle(value: string | null | undefined): TemplateStyle {
  if (value && TEMPLATE_STYLES.includes(value as TemplateStyle)) {
    return value as TemplateStyle;
  }
  return "professional";
}

function normalizeContent(content: Record<string, unknown>): Record<string, unknown> {
  const next = { ...content };
  const order = Array.isArray(next.section_order)
    ? next.section_order.filter((item): item is string => typeof item === "string")
    : [];
  const hidden = Array.isArray(next.hidden_sections)
    ? next.hidden_sections.filter((item): item is string => typeof item === "string")
    : [];
  next.section_order = order.length
    ? [...new Set([...order.filter((item) => SECTION_OPTIONS.includes(item)), ...SECTION_OPTIONS.filter((item) => !order.includes(item))])]
    : [...SECTION_OPTIONS];
  next.hidden_sections = hidden.filter((item) => SECTION_OPTIONS.includes(item));
  return next;
}

async function ensureRoots(): Promise<void> {
  await mkdir(resumeDataRoot(), { recursive: true });
  await mkdir(resumeOutputRoot(), { recursive: true });
  await mkdir(path.dirname(sidecarPath()), { recursive: true });
}

async function readSidecar(): Promise<SidecarData> {
  await ensureRoots();
  try {
    const raw = await readFile(sidecarPath(), "utf-8");
    const parsed = JSON.parse(raw) as SidecarData;
    if (parsed.version !== 1 || typeof parsed.items !== "object" || parsed.items === null) {
      return { version: 1, items: {} };
    }
    return parsed;
  } catch {
    return { version: 1, items: {} };
  }
}

async function writeSidecar(data: SidecarData): Promise<void> {
  await ensureRoots();
  await writeFile(sidecarPath(), JSON.stringify(data, null, 2), "utf-8");
}

async function fileHash(canonicalPath: string): Promise<string> {
  const buffer = await readFile(canonicalPath);
  return createHash("sha256").update(buffer).digest("hex");
}

async function listYamlPaths(): Promise<string[]> {
  await ensureRoots();
  const entries = await readdir(resumeDataRoot(), { withFileTypes: true });
  const files = entries
    .filter((entry) => entry.isFile() && /\.ya?ml$/i.test(entry.name))
    .map((entry) => path.join(resumeDataRoot(), entry.name));

  const withStats = await Promise.all(
    files.map(async (filePath) => ({
      filePath,
      mtime: (await stat(filePath)).mtimeMs,
    }))
  );

  return withStats.sort((left, right) => right.mtime - left.mtime).map((item) => item.filePath);
}

async function toRecord(canonicalPath: string, sidecar: SidecarData): Promise<ResumeRecord> {
  const hash = await fileHash(canonicalPath);
  const id = idFromPath(canonicalPath);
  const stats = await stat(canonicalPath);
  const side = sidecar.items[canonicalPath] ?? {};
  return {
    id,
    canonicalPath,
    displayName: side.display_name ?? titleFromStem(path.basename(canonicalPath, path.extname(canonicalPath))),
    linkedOpportunityId: side.linked_opportunity_id ?? null,
    templateStyle: normalizeTemplateStyle(side.template_style),
    latestPdfPath: side.latest_pdf_path ?? null,
    fileHash: hash,
    isArchived: false,
    updatedAt: stats.mtime.toISOString(),
    lastSyncStatus: side.last_sync_status ?? "not_attempted",
    syncError: side.sync_error ?? null,
  };
}

function indexReadFromRecord(record: ResumeRecord): ResumeDocumentIndexRead {
  return {
    id: record.id,
    display_name: record.displayName,
    canonical_path: record.canonicalPath,
    linked_opportunity_id: record.linkedOpportunityId,
    template_style: record.templateStyle,
    latest_pdf_path: record.latestPdfPath,
    file_hash: record.fileHash,
    is_archived: record.isArchived,
    updated_at: record.updatedAt,
    last_sync_status: record.lastSyncStatus,
    sync_error: record.syncError,
  };
}

async function setSidecarEntry(canonicalPath: string, patch: SidecarEntry): Promise<void> {
  const sidecar = await readSidecar();
  const prev = sidecar.items[canonicalPath] ?? {};
  sidecar.items[canonicalPath] = {
    ...prev,
    ...patch,
    updated_at: new Date().toISOString(),
  };
  await writeSidecar(sidecar);
}

export async function listResumes(): Promise<ResumeDocumentIndexRead[]> {
  const sidecar = await readSidecar();
  const paths = await listYamlPaths();
  const records = await Promise.all(paths.map((canonicalPath) => toRecord(canonicalPath, sidecar)));
  return records.map(indexReadFromRecord);
}

export async function getResume(resumeId: string): Promise<ResumeDocumentRead | null> {
  const sidecar = await readSidecar();
  const paths = await listYamlPaths();
  const canonicalPath = paths.find((filePath) => idFromPath(filePath) === resumeId);
  if (!canonicalPath) {
    return null;
  }
  const record = await toRecord(canonicalPath, sidecar);
  const contentRaw = await readFile(canonicalPath, "utf-8");
  const parsed = (YAML.parse(contentRaw) ?? {}) as Record<string, unknown>;
  return {
    ...indexReadFromRecord(record),
    content: normalizeContent(parsed),
  };
}

export async function updateResume(resumeId: string, payload: UpdatePayload): Promise<ResumeDocumentRead | null> {
  const existing = await getResume(resumeId);
  if (!existing) {
    return null;
  }
  const normalized = normalizeContent(payload.content);
  await writeFile(existing.canonical_path, YAML.stringify(normalized), "utf-8");
  await setSidecarEntry(existing.canonical_path, {
    display_name: payload.display_name ?? existing.display_name,
    template_style: normalizeTemplateStyle(payload.template_style ?? existing.template_style),
    linked_opportunity_id: payload.linked_opportunity_id ?? null,
    latest_pdf_path: existing.latest_pdf_path,
    file_hash: await fileHash(existing.canonical_path),
  });
  return getResume(resumeId);
}

export async function saveAsResume(resumeId: string, payload: DuplicatePayload): Promise<ResumeDocumentRead | null> {
  const existing = await getResume(resumeId);
  if (!existing) {
    return null;
  }
  await ensureRoots();
  const targetName = sanitizeFileName(payload.display_name);
  const targetPath = path.join(resumeDataRoot(), targetName);
  try {
    await stat(targetPath);
    throw new Error("exists");
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== "ENOENT") {
      throw new Error("A resume file with that name already exists.");
    }
  }

  const normalized = normalizeContent(payload.content);
  await writeFile(targetPath, YAML.stringify(normalized), "utf-8");

  await setSidecarEntry(targetPath, {
    display_name: payload.display_name,
    template_style: normalizeTemplateStyle(payload.template_style ?? existing.template_style),
    linked_opportunity_id: payload.linked_opportunity_id ?? null,
    latest_pdf_path: null,
    file_hash: await fileHash(targetPath),
  });

  return getResume(idFromPath(targetPath));
}

function templateFileName(style: TemplateStyle): string {
  if (style === "classic") {
    return "resume_classic.tex.j2";
  }
  if (style === "jake_new") {
    return "resume_jake_new.tex.j2";
  }
  return "resume.tex.j2";
}

export async function generateResume(resumeId: string): Promise<ResumeGenerateResult | null> {
  const resume = await getResume(resumeId);
  if (!resume) {
    return null;
  }

  const outputPdf = path.join(
    resumeOutputRoot(),
    `${path.basename(resume.canonical_path, path.extname(resume.canonical_path)).replace(/\s+/g, "_")}_resume.pdf`
  );

  const pythonCode = `import importlib.util, json, pathlib, os\n` +
    `library_root = pathlib.Path(${JSON.stringify(resumeLibraryRoot())})\n` +
    `output_pdf = pathlib.Path(${JSON.stringify(outputPdf)})\n` +
    `content = json.loads(os.environ['RESUME_CONTENT_JSON'])\n` +
    `template_name = ${JSON.stringify(templateFileName(resume.template_style))}\n` +
    `spec = importlib.util.spec_from_file_location('jobflow_resume_generator', str(library_root / 'resume_generator.py'))\n` +
    `if spec is None or spec.loader is None:\n    raise RuntimeError('Unable to load resume generator module')\n` +
    `module = importlib.util.module_from_spec(spec)\n` +
    `spec.loader.exec_module(module)\n` +
    `pdf_bytes, tex_source, log = module.generate_pdf(content, template_name=template_name)\n` +
    `generated = bool(pdf_bytes)\n` +
    `if generated:\n    output_pdf.parent.mkdir(parents=True, exist_ok=True)\n    output_pdf.write_bytes(pdf_bytes)\n` +
    `print(json.dumps({'generated': generated, 'pdf_path': str(output_pdf) if generated else None, 'tex_source': tex_source, 'log_excerpt': (log or '')[-4000:]}))\n`;

  const proc = spawnSync(process.env.PYTHON_BIN ?? "python3", ["-c", pythonCode], {
    encoding: "utf-8",
    env: {
      ...process.env,
      RESUME_CONTENT_JSON: JSON.stringify(resume.content),
    },
  });

  let parsed: {
    generated: boolean;
    pdf_path: string | null;
    tex_source: string;
    log_excerpt: string;
  } | null = null;

  try {
    parsed = JSON.parse(proc.stdout.trim()) as {
      generated: boolean;
      pdf_path: string | null;
      tex_source: string;
      log_excerpt: string;
    };
  } catch {
    parsed = null;
  }

  if (!parsed) {
    throw new Error(proc.stderr || "Failed to generate PDF via local Python generator.");
  }

  if (parsed.generated && parsed.pdf_path) {
    await setSidecarEntry(resume.canonical_path, {
      latest_pdf_path: parsed.pdf_path,
      template_style: resume.template_style,
      display_name: resume.display_name,
      linked_opportunity_id: resume.linked_opportunity_id,
      file_hash: await fileHash(resume.canonical_path),
    });
  }

  const refreshed = await getResume(resumeId);
  return {
    resume_id: resumeId,
    generated: parsed.generated,
    latest_pdf_path: refreshed?.latest_pdf_path ?? null,
    pdf_url: parsed.generated ? `/api/resume-studio/resumes/${resumeId}/pdf` : null,
    tex_source: parsed.tex_source,
    log_excerpt: parsed.log_excerpt,
  };
}

export async function readResumePdf(resumeId: string): Promise<{ buffer: Buffer; name: string } | null> {
  const resume = await getResume(resumeId);
  if (!resume) {
    return null;
  }
  const pdfPath = resume.latest_pdf_path;
  if (!pdfPath) {
    return null;
  }
  try {
    const buffer = await readFile(pdfPath);
    return { buffer, name: path.basename(pdfPath) };
  } catch {
    return null;
  }
}
