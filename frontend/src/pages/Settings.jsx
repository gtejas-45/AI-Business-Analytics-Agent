import { useState } from "react";
import {
  BrainCircuit,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Lock,
  LogOut,
  Moon,
  Save,
  Sun,
  User,
} from "lucide-react";

import { changePassword, updateMe } from "../services/api";

function Settings({
  user,
  onUserUpdated,
  darkMode,
  onToggleDarkMode,
  defaultUseLlm,
  onToggleDefaultUseLlm,
  onLogout,
}) {
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [purpose, setPurpose] = useState(user?.purpose || "");
  const [organization, setOrganization] = useState(user?.organization || "");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const [saving, setSaving] = useState(false);
  const [pwSaving, setPwSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function handleSaveProfile(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    try {
      setSaving(true);
      const res = await updateMe({
        full_name: fullName.trim(),
        purpose: purpose.trim(),
        organization: organization.trim() || null,
        preferences: {
          dark_mode: darkMode,
          default_use_llm: defaultUseLlm,
        },
      });
      onUserUpdated(res.user);
      setMessage("Profile and workspace preferences saved.");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to update settings.");
    } finally {
      setSaving(false);
    }
  }

  async function handleChangePassword(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    if (newPassword.length < 6) {
      setError("New password must be at least 6 characters.");
      return;
    }
    try {
      setPwSaving(true);
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setMessage("Password updated successfully.");
    } catch (err) {
      setError(err.response?.data?.detail || "Could not change password.");
    } finally {
      setPwSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
          Settings & Preferences
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Customize appearance (dark mode), default AI behavior, account profile, and session security.
        </p>
      </div>

      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-300">
          <CheckCircle2 size={18} />
          <span>{message}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {/* Appearance & AI Preferences */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <h3 className="font-bold text-slate-900 dark:text-white">
          Appearance & AI Mode
        </h3>
        <div className="mt-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-slate-100 p-2 text-slate-700 dark:bg-slate-800 dark:text-amber-300">
                {darkMode ? <Moon size={20} /> : <Sun size={20} />}
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-900 dark:text-white">
                  Dark Mode Theme
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Switch between light and dark workspace colors.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={onToggleDarkMode}
              className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
                darkMode
                  ? "bg-indigo-600 text-white"
                  : "border border-slate-300 bg-white text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              }`}
            >
              {darkMode ? "Dark Mode: ON" : "Light Mode: ON"}
            </button>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-violet-100 p-2 text-violet-700 dark:bg-violet-950 dark:text-violet-300">
                <BrainCircuit size={20} />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-900 dark:text-white">
                  Default Groq AI Mode
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Automatically enable Groq LLM in Cleaning, KPIs, and AI Analyst (falls back to built-in engine if limit exceeded).
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={onToggleDefaultUseLlm}
              className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
                defaultUseLlm
                  ? "bg-emerald-600 text-white"
                  : "border border-slate-300 bg-white text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              {defaultUseLlm ? "Groq AI Default: ON" : "Rule-Based Default: ON"}
            </button>
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Profile Form */}
        <form
          onSubmit={handleSaveProfile}
          className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900"
        >
          <div className="flex items-center gap-2">
            <User size={19} className="text-indigo-600" />
            <h3 className="font-bold text-slate-900 dark:text-white">
              Account Profile
            </h3>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
              Email (Read-Only)
            </label>
            <input
              type="text"
              value={user?.email || ""}
              disabled
              className="w-full rounded-xl border border-slate-200 bg-slate-100 px-3.5 py-2.5 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-800"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
              Full Name
            </label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
              Primary Purpose
            </label>
            <input
              type="text"
              value={purpose}
              onChange={(e) => setPurpose(e.target.value)}
              required
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
              Organization
            </label>
            <input
              type="text"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
            Save Profile & Preferences
          </button>
        </form>

        {/* Security & Logout */}
        <div className="space-y-6">
          <form
            onSubmit={handleChangePassword}
            className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-2">
              <Lock size={19} className="text-indigo-600" />
              <h3 className="font-bold text-slate-900 dark:text-white">
                Change Password
              </h3>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                Current Password
              </label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                New Password (min 6 chars)
              </label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>

            <button
              type="submit"
              disabled={pwSaving}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              {pwSaving && <Loader2 size={16} className="animate-spin" />}
              Update Password
            </button>
          </form>

          <div className="rounded-2xl border border-red-200 bg-red-50/50 p-6 dark:border-red-900/60 dark:bg-red-950/20">
            <h3 className="font-bold text-red-900 dark:text-red-300">
              Session Management
            </h3>
            <p className="mt-1 text-xs text-red-700 dark:text-red-400">
              Sign out from this browser. Your datasets and analysis history remain safely stored in PostgreSQL.
            </p>
            <button
              type="button"
              onClick={onLogout}
              className="mt-4 inline-flex items-center gap-2 rounded-xl bg-red-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-red-700"
            >
              <LogOut size={16} />
              Logout from Account
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Settings;
