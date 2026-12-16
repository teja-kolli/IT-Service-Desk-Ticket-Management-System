import { useEffect, useState } from "react";
import { Loader2, Mail, Phone, Save, ShieldCheck, UserRound } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import PageHeader from "../components/PageHeader.jsx";
import Avatar from "../components/Avatar.jsx";
import { RoleBadge } from "../components/Badge.jsx";
import { apiError } from "../services/api.js";
import { formatDate } from "../utils/format.js";

export default function ProfilePage() {
  const { user, saveProfile } = useAuth();
  const toast = useToast();
  const [form, setForm] = useState({ full_name: "", phone: "", department: "" });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || "",
        phone: user.phone || "",
        department: user.department || "",
      });
    }
  }, [user]);

  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    try {
      await saveProfile(form);
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(apiError(err, "Unable to update your profile."));
    } finally {
      setSaving(false);
    }
  };

  if (!user) return null;

  return (
    <div>
      <PageHeader title="Profile" subtitle="Manage your account details and review your access level." />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="card h-fit p-6">
          <div className="flex flex-col items-center text-center">
            <Avatar size="xl" name={user.full_name || user.email} />
            <h2 className="mt-3 text-lg font-bold text-slate-900">{user.full_name || user.email}</h2>
            <p className="text-sm text-slate-500">{user.email}</p>
            <div className="mt-2"><RoleBadge role={user.role} /></div>
          </div>
          <dl className="mt-6 space-y-3 border-t border-slate-100 pt-5 text-sm">
            <div className="flex items-center justify-between gap-3">
              <dt className="flex items-center gap-1.5 text-slate-400"><Mail size={14} /> Email</dt>
              <dd className="truncate font-medium text-slate-700">{user.email}</dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="flex items-center gap-1.5 text-slate-400"><Phone size={14} /> Phone</dt>
              <dd className="font-medium text-slate-700">{user.phone || "—"}</dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="flex items-center gap-1.5 text-slate-400"><UserRound size={14} /> Department</dt>
              <dd className="font-medium text-slate-700">{user.department || "—"}</dd>
            </div>
            <div className="flex items-center justify-between gap-3">
              <dt className="flex items-center gap-1.5 text-slate-400"><ShieldCheck size={14} /> Member since</dt>
              <dd className="font-medium text-slate-700">{formatDate(user.date_joined, false)}</dd>
            </div>
          </dl>
        </div>

        <form onSubmit={save} className="card space-y-5 p-6 lg:col-span-2">
          <div>
            <h3 className="text-sm font-bold text-slate-800">Personal information</h3>
            <p className="text-xs text-slate-500">Keep your contact details up to date so IT can reach you.</p>
          </div>
          <div>
            <label className="label">Full name</label>
            <input className="input" value={form.full_name} onChange={(event) => setForm({ ...form, full_name: event.target.value })} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Phone</label>
              <input className="input" placeholder="+1 555 0100" value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} />
            </div>
            <div>
              <label className="label">Department</label>
              <input className="input" placeholder="Finance" value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })} />
            </div>
          </div>
          <div>
            <label className="label">Email address</label>
            <input className="input bg-slate-50" value={user.email} disabled />
            <p className="mt-1 text-xs text-slate-400">Email changes must be requested from an administrator.</p>
          </div>
          <div className="flex justify-end border-t border-slate-100 pt-4">
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
              {saving ? "Saving…" : "Save changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
