import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { apiError } from "../services/api.js";

export default function RegisterPage() {
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    department: "",
    phone: "",
    password: "",
    password_confirm: "",
  });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { register, login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const update = (key) => (event) => setForm({ ...form, [key]: event.target.value });

  const onSubmit = async (event) => {
    event.preventDefault();
    setError("");
    if (form.password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    if (form.password !== form.password_confirm) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      await register({ ...form, email: form.email.trim() });
      await login({ email: form.email.trim(), password: form.password });
      toast.success("Account created. Welcome to HelpDesk Pro!");
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(apiError(err, "Unable to create your account."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card p-7 sm:p-8">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">Create your account</h1>
      <p className="mt-1 text-sm text-slate-500">
        Register as an employee to submit and track IT support requests.
      </p>

      {error && (
        <div className="mt-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
          {error}
        </div>
      )}

      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Full name</label>
            <input required className="input" placeholder="Jane Doe" value={form.full_name} onChange={update("full_name")} />
          </div>
          <div>
            <label className="label">Department</label>
            <input className="input" placeholder="Finance" value={form.department} onChange={update("department")} />
          </div>
        </div>

        <div>
          <label className="label">Work email</label>
          <input type="email" required className="input" placeholder="jane@company.com" value={form.email} onChange={update("email")} />
        </div>

        <div>
          <label className="label">Phone (optional)</label>
          <input className="input" placeholder="+1 555 0100" value={form.phone} onChange={update("phone")} />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Password</label>
            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                required
                className="input pr-10"
                placeholder="Min. 8 characters"
                value={form.password}
                onChange={update("password")}
              />
              <button
                type="button"
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                onClick={() => setShowPassword((current) => !current)}
                aria-label="Toggle password visibility"
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>
          <div>
            <label className="label">Confirm password</label>
            <input
              type={showPassword ? "text" : "password"}
              required
              className="input"
              placeholder="Repeat password"
              value={form.password_confirm}
              onChange={update("password_confirm")}
            />
          </div>
        </div>

        <button type="submit" disabled={loading} className="btn-primary w-full !py-3">
          {loading && <Loader2 size={16} className="animate-spin" />}
          {loading ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-slate-500">
        Already have an account?{" "}
        <Link to="/login" className="font-semibold text-brand-600 hover:text-brand-700">
          Sign in
        </Link>
      </p>
    </div>
  );
}
