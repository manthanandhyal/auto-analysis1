import { createFileRoute } from "@tanstack/react-router";
import { Bell, SlidersHorizontal, User } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { PageHeader, Panel, PrimaryButton } from "@/components/app/ui";
import { Switch } from "@/components/ui/switch";
import { useDataset } from "@/lib/dataset-context";
import type { UserSettings } from "@/lib/dataset-types";

export const Route = createFileRoute("/settings")({
  head: () => ({
    meta: [
      { title: "Settings – AutoInsight AI" },
      { name: "description", content: "Manage your profile, analysis preferences and notifications." },
      { property: "og:title", content: "Settings – AutoInsight AI" },
      { property: "og:description", content: "Manage your profile, analysis preferences and notifications." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: SettingsPage,
});

const field = "mt-1.5 w-full rounded-xl border border-input bg-background/50 px-3.5 py-2.5 text-sm outline-none focus:border-primary";

function SettingsPage() {
  const { settings, updateSettings } = useDataset();
  const [form, setForm] = useState<UserSettings>(settings);

  useEffect(() => {
    setForm(settings);
  }, [settings]);

  const handleSave = () => {
    updateSettings(form);
    toast.success("Settings saved");
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader title="Settings" />
      <Panel title="Profile" icon={User}>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm text-muted-foreground">
            Full name
            <input
              className={field}
              placeholder="Enter your full name"
              value={form.fullName}
              onChange={(e) => setForm((prev) => ({ ...prev, fullName: e.target.value }))}
            />
          </label>
          <label className="text-sm text-muted-foreground">
            Email
            <input
              type="email"
              className={field}
              placeholder="you@example.com"
              value={form.email}
              onChange={(e) => setForm((prev) => ({ ...prev, email: e.target.value }))}
            />
          </label>
        </div>
      </Panel>
      <Panel title="Analysis Preferences" icon={SlidersHorizontal}>
        <div className="flex items-center justify-between border-t border-border py-3 first:border-0">
          <span className="text-sm">Auto-clean datasets after upload</span>
          <Switch
            checked={form.autoClean}
            onCheckedChange={(checked) => setForm((prev) => ({ ...prev, autoClean: checked }))}
          />
        </div>
        <div className="flex items-center justify-between border-t border-border py-3">
          <span className="text-sm">Generate AI insights automatically</span>
          <Switch
            checked={form.autoInsights}
            onCheckedChange={(checked) => setForm((prev) => ({ ...prev, autoInsights: checked }))}
          />
        </div>
        <div className="flex items-center justify-between border-t border-border py-3">
          <span className="text-sm">Detect outliers</span>
          <Switch
            checked={form.detectOutliers}
            onCheckedChange={(checked) => setForm((prev) => ({ ...prev, detectOutliers: checked }))}
          />
        </div>
      </Panel>
      <Panel title="Notifications" icon={Bell}>
        <div className="flex items-center justify-between border-t border-border py-3 first:border-0">
          <span className="text-sm">Email when analysis completes</span>
          <Switch
            checked={form.emailOnComplete}
            onCheckedChange={(checked) => setForm((prev) => ({ ...prev, emailOnComplete: checked }))}
          />
        </div>
        <div className="flex items-center justify-between border-t border-border py-3">
          <span className="text-sm">Weekly summary report</span>
          <Switch
            checked={form.weeklySummary}
            onCheckedChange={(checked) => setForm((prev) => ({ ...prev, weeklySummary: checked }))}
          />
        </div>
      </Panel>
      <div className="flex justify-end">
        <PrimaryButton onClick={handleSave}>Save changes</PrimaryButton>
      </div>
    </div>
  );
}
