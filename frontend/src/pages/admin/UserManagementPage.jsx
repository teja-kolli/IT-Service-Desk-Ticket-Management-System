import { useEffect, useMemo, useState } from "react";
import { Loader2, Pencil, Plus, Power, ShieldCheck, UserPlus, Users } from "lucide-react";
import PageHeader from "../../components/PageHeader.jsx";
import SearchInput from "../../components/SearchInput.jsx";
import Select from "../../components/Select.jsx";
import Avatar from "../../components/Avatar.jsx";
import Modal from "../../components/Modal.jsx";
import ConfirmDialog from "../../components/ConfirmDialog.jsx";
import { RoleBadge } from "../../components/Badge.jsx";
import { EmptyState, ErrorState, SkeletonRows } from "../../components/Feedback.jsx";
import { useDebounce } from "../../hooks/useDebounce.js";
import { useToast } from "../../context/ToastContext.jsx";
import { apiError } from "../../services/api.js";
import { createUser, fetchUsers, updateUser } from "../../services/admin.js";
import { formatDate } from "../../utils/format.js";

const roleOptions = [
  { value: "employee", label: "Employee" },
  { value: "agent", label: "IT Support Agent" },
  { value: "admin", label: "Administrator" },
];

const emptyForm = {
  full_name: "",
  email: "",
  phone: "",
  department: "",
  role: "employee",
  password: "",
  is_active: true,
};

export default function UserManagementPage({ agentsOnly = false }) {
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState("");
  const [role, setRole] = useState(agentsOnly ? "agent" : "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [deactivating, setDeactivating] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);
  const debouncedSearch = useDebounce(search);
  const toast = useToast();

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchUsers({
        ...(debouncedSearch ? { search: debouncedSearch } : {}),
        ...(role ? { role } : {}),
      });
      setUsers(data.results || []);
    } catch (err) {
      setError(apiError(err, "Unable to load users."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedSearch, role]);

  const openCreate = () => {
    setEditing(null);
    setForm(emptyForm);
    setFormError("");
    setModalOpen(true);
  };

  const openEdit = (user) => {
    setEditing(user);
    setForm({
      full_name: user.full_name,
      email: user.email,
      phone: user.phone || "",
      department: user.department || "",
      role: user.role,
      password: "",
      is_active: user.is_active,
    });
    setFormError("");
    setModalOpen(true);
  };

  const save = async () => {
    setFormError("");
    if (!form.full_name.trim() || !form.email.trim()) {
      setFormError("Full name and email are required.");
      return;
    }
    if (!editing && form.password.length < 8) {
      setFormError("New accounts need a password of at least 8 characters.");
      return;
    }
    setSaving(true);
    try {
      const payload = { ...form };
      if (editing && !payload.password) delete payload.password;
      if (editing) {
        await updateUser(editing.id, payload);
        toast.success("User updated successfully.");
      } else {
        await createUser(payload);
        toast.success("User created successfully.");
      }
      setModalOpen(false);
      load();
    } catch (err) {
      setFormError(apiError(err, "Unable to save the user."));
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async () => {
    if (!deactivating) return;
    setActionLoading(true);
    try {
      await updateUser(deactivating.id, { is_deactivated: !deactivating.is_deactivated });
      toast.success(deactivating.is_deactivated ? "Account reactivated." : "Account deactivated.");
      setDeactivating(null);
      load();
    } catch (err) {
      toast.error(apiError(err, "Unable to update the account."));
    } finally {
      setActionLoading(false);
    }
  };

  const counts = useMemo(
    () => ({
      total: users.length,
      active: users.filter((item) => item.is_active).length,
      agents: users.filter((item) => item.role === "agent").length,
    }),
    [users]
  );

  return (
    <div>
      <PageHeader
        title={agentsOnly ? "Agent management" : "User management"}
        subtitle={
          agentsOnly
            ? "Manage support agents and monitor their availability."
            : "Create accounts, assign roles, and deactivate users who no longer need access."
        }
        actions={
          <button className="btn-primary" onClick={openCreate}>
            <UserPlus size={16} /> {agentsOnly ? "Add agent" : "Add user"}
          </button>
        }
      />

      <div className="mb-4 grid gap-3 sm:grid-cols-3">
        <div className="card flex items-center gap-3 p-4">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600"><Users size={18} /></div>
          <div><p className="text-xs font-semibold uppercase text-slate-400">Accounts shown</p><p className="text-xl font-bold text-slate-900">{counts.total}</p></div>
        </div>
        <div className="card flex items-center gap-3 p-4">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600"><Power size={18} /></div>
          <div><p className="text-xs font-semibold uppercase text-slate-400">Active</p><p className="text-xl font-bold text-slate-900">{counts.active}</p></div>
        </div>
        <div className="card flex items-center gap-3 p-4">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-50 text-violet-600"><ShieldCheck size={18} /></div>
          <div><p className="text-xs font-semibold uppercase text-slate-400">Agents</p><p className="text-xl font-bold text-slate-900">{counts.agents}</p></div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center">
          <SearchInput value={search} onChange={setSearch} placeholder="Search by name or email…" className="sm:max-w-xs" />
          <Select
            value={role}
            onChange={setRole}
            placeholder="All roles"
            options={roleOptions}
            className="sm:max-w-[200px]"
          />
        </div>

        {error ? (
          <div className="p-4"><ErrorState message={error} onRetry={load} /></div>
        ) : loading ? (
          <SkeletonRows rows={6} cols={4} />
        ) : users.length === 0 ? (
          <EmptyState title="No users found" message="Try a different search or role filter." action={<button className="btn-primary" onClick={openCreate}><Plus size={16} /> Add user</button>} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] border-collapse">
              <thead className="table-head">
                <tr>
                  <th className="px-4 py-3 font-semibold">User</th>
                  <th className="px-4 py-3 font-semibold">Role</th>
                  <th className="px-4 py-3 font-semibold">Department</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold">Joined</th>
                  <th className="px-4 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/70">
                    <td className="table-cell">
                      <div className="flex items-center gap-2.5">
                        <Avatar name={item.full_name || item.email} />
                        <div className="min-w-0">
                          <p className="truncate font-semibold text-slate-800">{item.full_name || "—"}</p>
                          <p className="truncate text-xs text-slate-400">{item.email}</p>
                        </div>
                      </div>
                    </td>
                    <td className="table-cell"><RoleBadge role={item.role} /></td>
                    <td className="table-cell text-slate-500">{item.department || "—"}</td>
                    <td className="table-cell">
                      <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${item.is_active ? "bg-emerald-50 text-emerald-700 ring-emerald-600/20" : "bg-rose-50 text-rose-700 ring-rose-600/20"}`}>
                        {item.is_active ? "Active" : "Deactivated"}
                      </span>
                    </td>
                    <td className="table-cell whitespace-nowrap text-slate-500">{formatDate(item.date_joined, false)}</td>
                    <td className="table-cell">
                      <div className="flex items-center justify-end gap-1">
                        <button className="btn-ghost !px-2 !py-1.5" onClick={() => openEdit(item)} title="Edit user">
                          <Pencil size={15} />
                        </button>
                        <button
                          className={`btn-ghost !px-2 !py-1.5 ${item.is_active ? "hover:!text-rose-600" : "hover:!text-emerald-600"}`}
                          onClick={() => setDeactivating(item)}
                          title={item.is_active ? "Deactivate user" : "Reactivate user"}
                        >
                          <Power size={15} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Edit user" : agentsOnly ? "Add support agent" : "Add user"}
        description={editing ? "Update account details and role." : "Create a new account with the appropriate access level."}
        footer={
          <>
            <button className="btn-secondary" onClick={() => setModalOpen(false)} disabled={saving}>Cancel</button>
            <button className="btn-primary" onClick={save} disabled={saving}>
              {saving && <Loader2 size={16} className="animate-spin" />}
              {editing ? "Save changes" : "Create account"}
            </button>
          </>
        }
      >
        {formError && (
          <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-medium text-rose-700">
            {formError}
          </div>
        )}
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Full name</label>
              <input className="input" value={form.full_name} onChange={(event) => setForm({ ...form, full_name: event.target.value })} />
            </div>
            <div>
              <label className="label">Email</label>
              <input type="email" className="input" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Phone</label>
              <input className="input" value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} />
            </div>
            <div>
              <label className="label">Department</label>
              <input className="input" value={form.department} onChange={(event) => setForm({ ...form, department: event.target.value })} />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Role</label>
              <Select value={form.role} onChange={(value) => setForm({ ...form, role: value })} options={roleOptions} />
            </div>
            <div>
              <label className="label">{editing ? "New password (optional)" : "Temporary password"}</label>
              <input type="password" className="input" placeholder="Min. 8 characters" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} />
            </div>
          </div>
        </div>
      </Modal>

      <ConfirmDialog
        open={Boolean(deactivating)}
        onClose={() => setDeactivating(null)}
        onConfirm={toggleActive}
        loading={actionLoading}
        danger={deactivating?.is_active}
        title={deactivating?.is_active ? "Deactivate this account?" : "Reactivate this account?"}
        message={
          deactivating?.is_active
            ? `${deactivating?.full_name || deactivating?.email} will no longer be able to sign in. Their ticket history is preserved.`
            : `${deactivating?.full_name || deactivating?.email} will regain access to the service desk.`
        }
        confirmLabel={deactivating?.is_active ? "Deactivate" : "Reactivate"}
      />
    </div>
  );
}
