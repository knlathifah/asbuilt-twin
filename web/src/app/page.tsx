import { readFile } from "node:fs/promises";
import path from "node:path";
import { SiteNav } from "@/components/site-nav";
import type { QaIssue } from "@/components/twin-map";
import { TwinSection } from "@/components/twin-section";
import { ruleLabels, runReport } from "@/lib/report";
import { site } from "@/lib/site";

type IssueCollection = {
  features: {
    geometry: { coordinates: [number, number] };
    properties: { rule: string; severity: "error" | "warning"; message: string; source_ref: string };
  }[];
};

async function loadIssues(): Promise<QaIssue[]> {
  const file = path.join(process.cwd(), "public", "data", "qa_issues.geojson");
  const data = JSON.parse(await readFile(file, "utf-8")) as IssueCollection;
  return data.features
    .map((f) => ({
      id: `${f.properties.source_ref}:${f.properties.rule}`,
      rule: f.properties.rule,
      severity: f.properties.severity,
      message: f.properties.message,
      coordinates: f.geometry.coordinates,
    }))
    .sort((a, b) => (a.severity === b.severity ? a.rule.localeCompare(b.rule) : a.severity === "error" ? -1 : 1));
}

const PROBLEMS = [
  {
    title: "The network lives in CAD layers",
    body: "Contractors hand over AutoCAD as-builts. Pipe size is buried in a layer name, valve IDs sit in block attributes, and none of it is queryable.",
  },
  {
    title: "Digitising by hand does not scale",
    body: "Every handover means someone re-draws pipes in GIS and retypes attributes. A district with hundreds of drawings is months of work.",
  },
  {
    title: "Errors surface after publishing",
    body: "A duplicate valve ID or a pipe that stops 4 m short only shows up when an isolation trace fails in the field.",
  },
];

const STAGES = [
  {
    step: "Ingest",
    tool: "FME Flow",
    body: "Reads DWG, repairs micro-gaps, tags the CRS and writes one DXF per drawing. Triggered when a contractor drops files in the handover share.",
    runs: "Needs an FME licence. Workspace spec in /fme",
  },
  {
    step: "Extract",
    tool: "Python, ezdxf",
    body: "Pulls model-space lines, polylines and blocks with their attributes. Drawings are processed in parallel, one worker per file.",
    runs: "Runs in CI on every push",
  },
  {
    step: "Map",
    tool: "YAML rules",
    body: "Regex rules turn DC-PIPE-SUPPLY-DN400 into flow SUPPLY and diameter 400. Adding a layer is a config change reviewed in a pull request, not a code change.",
    runs: "Runs in CI on every push",
  },
  {
    step: "Validate",
    tool: "Shapely, STRtree",
    body: "Checks required fields, coded domains, ranges, unique asset IDs, site extent and pipe connectivity. Failing features are quarantined, not dropped silently.",
    runs: "Runs in CI on every push",
  },
  {
    step: "Load",
    tool: "ArcPy, ArcGIS Enterprise, Oracle",
    body: "Writes the file geodatabase, pushes hosted feature layers in batches and logs the run to an Oracle audit table through a PL/SQL package.",
    runs: "Needs ArcGIS Pro, Enterprise and Oracle. Credentials from environment only",
  },
];

export default async function Home() {
  const issues = await loadIssues();
  const r = runReport;
  const quarantinePct = (r.error_rate * 100).toFixed(1);
  const gatePct = (r.max_error_rate * 100).toFixed(0);

  return (
    <>
      <SiteNav repoUrl={site.repoUrl} />
      <main id="main" className="mx-auto max-w-[1200px] px-6 md:px-12 lg:px-16">
        <section id="top" className="pb-24 pt-40 md:pb-32 md:pt-48">
          <h1 className="max-w-[46rem] font-display text-5xl font-extrabold leading-[1.05] tracking-tight md:text-7xl">
            As-built drawings in. A validated network twin out.
          </h1>
          <p className="mt-8 max-w-[38rem] text-lg leading-relaxed text-fg-2">
            A config-driven pipeline that turns AutoCAD as-builts of a district cooling network into checked GIS
            layers, quarantines what fails QA, and publishes the rest to ArcGIS.
          </p>
          <div className="mt-10 flex flex-wrap items-center gap-6">
            <a
              href="#twin"
              className="inline-flex min-h-12 items-center bg-supply px-6 text-[15px] font-semibold tracking-wide text-bg transition-colors duration-150 hover:bg-supply-hover"
            >
              Open the twin viewer
            </a>
            <a
              href={site.repoUrl}
              className="text-sm text-fg-2 underline decoration-line underline-offset-4 transition-colors duration-150 hover:text-fg"
            >
              Read the source
            </a>
          </div>

          <dl className="mt-20 grid grid-cols-2 gap-px border border-line bg-line md:grid-cols-4">
            <Stat label="CAD entities mapped" value={r.features_total} />
            <Stat label="Published to GIS" value={r.features_published} />
            <Stat label="Quarantined by QA" value={r.features_quarantined} tone="error" />
            <Stat label={`Gate: ${quarantinePct}% of ${gatePct}% allowed`} value={r.passed ? "Pass" : "Fail"} />
          </dl>
          <p className="mt-3 font-mono text-xs text-fg-3">
            Figures come from the last pipeline run on {r.sources.join(", ")}. The drawing and network are fictional.
          </p>
        </section>

        <Section id="problem" index="01" title="Why automate the handover">
          <div className="grid gap-px bg-line md:grid-cols-3">
            {PROBLEMS.map((p) => (
              <article key={p.title} className="bg-bg p-6 md:p-8">
                <h3 className="font-display text-xl font-semibold leading-snug">{p.title}</h3>
                <p className="mt-3 leading-relaxed text-fg-2">{p.body}</p>
              </article>
            ))}
          </div>
        </Section>

        <Section id="pipeline" index="02" title="Five stages, one config file">
          <ol className="border-t border-line">
            {STAGES.map((s, i) => (
              <li key={s.step} className="grid gap-4 border-b border-line py-8 md:grid-cols-[4rem_12rem_1fr]">
                <span className="font-mono text-sm text-fg-3">{String(i + 1).padStart(2, "0")}</span>
                <div>
                  <h3 className="font-display text-2xl font-semibold">{s.step}</h3>
                  <p className="mt-1 font-mono text-xs text-supply">{"// "}{s.tool}</p>
                </div>
                <div>
                  <p className="max-w-[40rem] leading-relaxed text-fg-2">{s.body}</p>
                  <p className="mt-3 font-mono text-xs text-fg-3">{s.runs}</p>
                </div>
              </li>
            ))}
          </ol>
        </Section>

        <Section
          id="twin"
          index="03"
          title="The twin, straight from the pipeline"
          lede="Every feature on this map was written by the Load stage. Red circles are quarantined features, yellow triangles are warnings. Select Locate in the table to fly to one."
        >
          <TwinSection issues={issues} />
          <dl className="mt-8 grid gap-x-10 gap-y-4 sm:grid-cols-2 lg:grid-cols-3">
            {Object.entries(r.issues_by_rule).map(([rule, count]) => (
              <div key={rule} className="border-t border-line pt-3">
                <dt className="text-sm font-medium">
                  {ruleLabels[rule]?.label ?? rule} <span className="font-mono text-fg-3">×{count}</span>
                </dt>
                <dd className="mt-1 text-sm text-fg-3">{ruleLabels[rule]?.detail}</dd>
              </div>
            ))}
          </dl>
        </Section>

        <Section id="delivery" index="04" title="Shipped through CI/CD">
          <div className="grid gap-px bg-line md:grid-cols-2">
            <article className="bg-bg p-6 md:p-8">
              <p className="font-mono text-xs uppercase tracking-[0.1em] text-fg-3">Pull request</p>
              <h3 className="mt-3 font-display text-xl font-semibold">Checks, then a preview URL</h3>
              <p className="mt-3 leading-relaxed text-fg-2">
                Ruff, pytest, a secret scan and a data-drift check run first. The drift check re-runs the pipeline and
                fails if the committed map data no longer matches the drawing. Only then does Vercel build a preview.
              </p>
            </article>
            <article className="bg-bg p-6 md:p-8">
              <p className="font-mono text-xs uppercase tracking-[0.1em] text-fg-3">Merge to main</p>
              <h3 className="mt-3 font-display text-xl font-semibold">Production, behind an approval</h3>
              <p className="mt-3 leading-relaxed text-fg-2">
                The same checks run again, and the production deploy waits in a protected GitHub environment. Tokens
                live in environment secrets, never in the repository.
              </p>
            </article>
          </div>
        </Section>
      </main>

      <footer className="mt-16 border-t border-line">
        <div className="mx-auto flex max-w-[1200px] flex-col gap-3 px-6 py-10 text-sm text-fg-3 md:flex-row md:justify-between md:px-12 lg:px-16">
          <p>
            Built by {site.author}. Sample data is fictional and does not describe a real network.
          </p>
          <p className="font-mono text-xs">env: {site.environment}</p>
        </div>
      </footer>
    </>
  );
}

function Section({
  id,
  index,
  title,
  lede,
  children,
}: {
  id: string;
  index: string;
  title: string;
  lede?: string;
  children: React.ReactNode;
}) {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="scroll-mt-24 border-t border-line py-16 md:py-24">
      <p className="font-mono text-xs uppercase tracking-[0.1em] text-fg-3">[ {index} ]</p>
      <h2 id={`${id}-title`} className="mt-4 max-w-[40rem] font-display text-3xl font-bold leading-tight md:text-4xl">
        {title}
      </h2>
      {lede && <p className="mt-4 max-w-[40rem] leading-relaxed text-fg-2">{lede}</p>}
      <div className="mt-12">{children}</div>
    </section>
  );
}

function Stat({ label, value, tone }: { label: string; value: string | number; tone?: "error" }) {
  return (
    <div className="bg-bg p-5 md:p-6">
      <dt className="text-sm text-fg-3">{label}</dt>
      <dd className={`mt-2 font-display text-4xl font-bold tabular-nums ${tone === "error" ? "text-qa-error" : ""}`}>
        {value}
      </dd>
    </div>
  );
}
