import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, Loader2, Send } from "lucide-react";
import PageHeader from "../components/PageHeader.jsx";
import Select from "../components/Select.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { apiError } from "../services/api.js";
import { CATEGORIES, PRIORITIES, createTicket } from "../services/tickets.js";

const tips = [
  "Describe what happened and what you expected to happen.",
  "Include exact error messages or screenshots references when possible.",
  "Mention which device, application, or account is affected.",
  "Choose the closest category and a realistic priority.",
];

export default function CreateTicketPage() {
  const [form, setForm] = useState({
    title: "",
    description: "",
    category: "hardware",
    priority: "medium",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const toast = useToast();
  const navigate = useNavigate();

  const update = (key) => (event) => setForm({ ...form, [key]: event.target.value });

  const onSubmit = async (event) => {
    event.preventDefault();
    setError("");
    if (form.title.trim().length < 5) {
      setError("Please provide a descriptive title (at least 5 characters).");
      return;
    }
    if (form.description.trim().length < 20) {
      setError("Please describe the issue in at least 20 characters so IT can help quickly.");
      return;
    }
    setLoading(true);
    try {
      const ticket = await createTicket(form);
      toast.success(`Ticket ${ticket.ticket_id} created successfully.`);
      navigate(`/tickets/${ticket.ticket_id}`);
    } catch (err) {
      setError(apiError(err, "Unable to create the ticket."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Create a support ticket"
        subtitle="Tell us what is going on and our IT team will take it from there."
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={onSubmit} className="card space-y-5 p-6 lg:col-span-2">
          {error && (
            <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              <AlertTriangle size={16} className="mt-0.5 shrink-0" /> {error}
            </div>
          )}

          <div>
            <label className="label" htmlFor="title">Ticket title</label>
            <input
              id="title"
              required
              maxLength={200}
              className="input"
              placeholder="e.g. Laptop will not connect to office Wi-Fi"
              value={form.title}
              onChange={update("title")}
            />
            <p className="mt-1 text-xs text-slate-400">{form.title.length}/200 characters</p>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Category</label>
              <Select value={form.category} onChange={(value) => setForm({ ...form, category: value })} options={CATEGORIES} />
            </div>
            <div>
              <label className="label">Priority</label>
              <Select value={form.priority} onChange={(value) => setForm({ ...form, priority: value })} options={PRIORITIES} />
            </div>
          </div>

          <div>
            <label className="label" htmlFor="description">Detailed description</label>
            <textarea
              id="description"
              required
              rows={8}
              className="input resize-y"
              placeholder="Describe the problem, when it started, any error messages, and what you have already tried…"
              value={form.description}
              onChange={update("description")}
            />
          </div>

          <div className="flex flex-col-reverse gap-2 border-t border-slate-100 pt-4 sm:flex-row sm:justify-end">
            <button type="button" className="btn-secondary" onClick={() => navigate(-1)} disabled={loading}>
              Cancel
            </button>
            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
              {loading ? "Submitting…" : "Submit ticket"}
            </button>
          </div>
        </form>

        <aside className="space-y-4">
          <div className="card p-5">
            <h3 className="text-sm font-bold text-slate-800">Tips for a faster resolution</h3>
            <ul className="mt-3 space-y-2.5">
              {tips.map((tip) => (
                <li key={tip} className="flex items-start gap-2 text-sm text-slate-600">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-500" />
                  {tip}
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-2xl border border-amber-100 bg-amber-50 p-5">
            <h3 className="flex items-center gap-2 text-sm font-bold text-amber-800">
              <AlertTriangle size={16} /> Critical incidents
            </h3>
            <p className="mt-1.5 text-sm leading-relaxed text-amber-700">
              For security incidents or outages affecting multiple people, choose Critical priority and
              contact the service desk directly as well.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
