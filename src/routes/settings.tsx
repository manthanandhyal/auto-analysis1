import { createFileRoute } from "@tanstack/react-router";
import { Bell, User, SlidersHorizontal } from "lucide-react";
import { toast } from "sonner";
import { Switch } from "@/components/ui/switch";
import { PageHeader, Panel, PrimaryButton } from "@/components/app/ui";

export const Route = createFileRoute("/settings")({
  head: () => ({ meta: [
    { title: "Settings – AutoInsight AI" }, { name: "description", content: "Manage your profile, analysis preferences and notifications." },
    { property: "og:title", content: "Settings – AutoInsight AI" }, { property: "og:description", content: "Manage your profile, analysis preferences and notifications." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: SettingsPage,
});

const field = "mt-1.5 w-full rounded-xl border border-input bg-background/50 px-3.5 py-2.5 text-sm outline-none focus:border-primary";

function SettingsPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader title="Settings" />
      <Panel title="Profile" icon={User}>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm text-muted-foreground">Full name<input className={field} defaultValue="Divya Sharma" /></label>
          <label className="text-sm text-muted-foreground">Email<input className={field} defaultValue="divya@company.com" /></label>
        </div>
      </Panel>
      <Panel title="Analysis Preferences" icon={SlidersHorizontal}>
        {["Auto-clean datasets after upload", "Generate AI insights automatically", "Detect outliers"].map((l, i) => (
          <div key={l} className="flex items-center justify-between border-t border-border py-3 first:border-0"><span className="text-sm">{l}</span><Switch defaultChecked={i < 2} /></div>
        ))}
      </Panel>
      <Panel title="Notifications" icon={Bell}>
        {["Email when analysis completes", "Weekly summary report"].map((l) => (
          <div key={l} className="flex items-center justify-between border-t border-border py-3 first:border-0"><span className="text-sm">{l}</span><Switch defaultChecked /></div>
        ))}
      </Panel>
      <div className="flex justify-end"><PrimaryButton onClick={() => toast.success("Settings saved")}>Save changes</PrimaryButton></div>
    </div>
  );
}
