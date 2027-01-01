"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Bell, Camera, Lock, Save, Shield, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch, absoluteMediaUrl } from "@/lib/api";
import { setupPushNotifications } from "@/lib/pushNotifications";

const DEFAULT_PRIVACY = {
  profile_visibility: "public",
  show_email: false,
  show_phone: false,
  allow_messages: true,
  show_online_status: true,
};

const DEFAULT_NOTIFS = {
  email_notifications: true,
  application_updates: true,
  message_notifications: true,
  payment_notifications: true,
  marketing_emails: false,
  push_enabled: true,
};

export default function SettingsPage() {
  const { user, loading, refreshMe } = useAuth();
  const [privacy, setPrivacy] = useState(DEFAULT_PRIVACY);
  const [notifs, setNotifs] = useState(DEFAULT_NOTIFS);
  const [profile, setProfile] = useState({
    first_name: "",
    last_name: "",
    phone: "",
    city: "",
    country: "Cameroun",
  });
  const [avatarFile, setAvatarFile] = useState<File | null>(null);
  const [avatarPreview, setAvatarPreview] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);
  const [pushStatus, setPushStatus] = useState<string | null>(null);
  const [pushBusy, setPushBusy] = useState(false);

  useEffect(() => {
    if (!user) return;
    const p = (user as any).privacy_settings || {};
    const n = (user as any).notification_settings || {};
    setPrivacy({ ...DEFAULT_PRIVACY, ...p });
    setNotifs({ ...DEFAULT_NOTIFS, ...n });
    setProfile({
      first_name: user.first_name || "",
      last_name: user.last_name || "",
      phone: user.phone || "",
      city: user.city || "",
      country: user.country || "Cameroun",
    });
    setAvatarPreview(absoluteMediaUrl(user.avatar) || null);
  }, [user]);

  const save = async () => {
    setSaving(true);
    setMessage(null);
    try {
      await apiFetch("/auth/me/", {
        method: "PATCH",
        body: JSON.stringify({ privacy_settings: privacy, notification_settings: notifs }),
      });
      await refreshMe();
      setMessage("Paramètres enregistrés.");
    } catch (e: any) {
      setMessage(e?.message || "Impossible d'enregistrer les paramètres.");
    } finally {
      setSaving(false);
    }
  };

  const enablePush = async () => {
    setPushBusy(true);
    setPushStatus(null);
    try {
      const res = await setupPushNotifications();
      if (res.ok) {
        const next = { ...notifs, push_enabled: true };
        setNotifs(next);
        await apiFetch("/auth/me/", { method: "PATCH", body: JSON.stringify({ notification_settings: next }) });
        await refreshMe();
        setPushStatus("Notifications push activées sur cet appareil.");
      } else {
        const map: Record<string, string> = {
          denied: "Permission notifications refusée par le navigateur.",
          unsupported: "Notifications push non supportées sur cet appareil/navigateur.",
          "missing-config": "Configuration Firebase manquante.",
          "no-token": "Impossible d'obtenir le token de notification.",
          "sw-unavailable": "Service worker indisponible.",
        };
        setPushStatus(map[res.reason] || "Activation push impossible.");
      }
    } catch (e: any) {
      setPushStatus(e?.message || "Activation push impossible.");
    } finally {
      setPushBusy(false);
    }
  };

  const saveProfile = async () => {
    setSavingProfile(true);
    setMessage(null);
    try {
      const form = new FormData();
      form.append("first_name", profile.first_name);
      form.append("last_name", profile.last_name);
      form.append("phone", profile.phone);
      form.append("city", profile.city);
      form.append("country", profile.country);
      if (avatarFile) form.append("avatar", avatarFile);
      await apiFetch("/auth/me/", { method: "PATCH", body: form });
      await refreshMe();
      setAvatarFile(null);
      setMessage("Profil mis à jour.");
    } catch (e: any) {
      setMessage(e?.message || "Impossible de mettre à jour le profil.");
    } finally {
      setSavingProfile(false);
    }
  };

  if (loading) return <div className="container" style={{ paddingTop: "2rem" }}>Chargement...</div>;
  if (!user) {
    return (
      <div className="container" style={{ paddingTop: "2rem", maxWidth: 760 }}>
        <div className="card">Connectez-vous pour accéder aux paramètres. <Link href="/connexion" style={{ color: "var(--primary)" }}>Se connecter</Link></div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: "2rem", paddingBottom: "2.5rem", maxWidth: 980 }}>
      <div className="page-heading">
        <p className="eyebrow">Compte</p>
        <h1 className="page-title">Paramètres</h1>
        <p className="page-subtitle">Gérez votre profil, votre confidentialité, vos notifications et vos préférences Prime Job.</p>
      </div>

      {message && <div className={`notice ${/impossible|erreur|échec|expir/i.test(message) ? "notice-error" : "notice-success"}`} style={{ marginBottom: "1rem" }}>{message}</div>}

      <div className="card form-card" style={{ marginBottom: "1rem" }}>
        <div className="form-card-head">
          <div style={{ display: "flex", gap: "0.8rem", alignItems: "flex-start" }}>
            <div className="form-card-icon"><User size={20} /></div>
            <div>
              <h2 className="form-card-title">Profil utilisateur</h2>
              <p className="form-card-sub">Vos informations personnelles et votre photo de profil.</p>
            </div>
          </div>
        </div>
        <div style={{ display: "flex", gap: "1rem", alignItems: "center", flexWrap: "wrap" }}>
          <div style={{ width: 84, height: 84, borderRadius: "22px", background: "linear-gradient(135deg, #F5F3FF, #EDE9FE)", border: "1px solid #D8CCFA", overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
            {avatarPreview ? (
              <img src={avatarPreview} alt="Photo de profil" style={{ width: "100%", height: "100%", objectFit: "cover" }} onError={() => setAvatarPreview(null)} />
            ) : (
              <User size={30} color="var(--violet)" />
            )}
          </div>
          <div>
            <label className="btn btn-secondary btn-sm" style={{ cursor: "pointer", display: "inline-flex", gap: "0.4rem", alignItems: "center" }}>
              <Camera size={15} /> Changer la photo
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                hidden
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (!f) return;
                  setAvatarFile(f);
                  setAvatarPreview(URL.createObjectURL(f));
                }}
              />
            </label>
            <p className="field-hint" style={{ marginTop: "0.4rem" }}>JPG, PNG ou WEBP. Visible selon vos paramètres de confidentialité.</p>
          </div>
        </div>

        <div className="grid grid-2" style={{ gap: "0.9rem" }}>
          <div>
            <label className="label">Prénom</label>
            <input className="input" value={profile.first_name} onChange={(e) => setProfile({ ...profile, first_name: e.target.value })} />
          </div>
          <div>
            <label className="label">Nom</label>
            <input className="input" value={profile.last_name} onChange={(e) => setProfile({ ...profile, last_name: e.target.value })} />
          </div>
          <div>
            <label className="label">Téléphone / WhatsApp</label>
            <input className="input" value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} placeholder="Ex: 6XXXXXXXX" />
          </div>
          <div>
            <label className="label">Ville</label>
            <input className="input" value={profile.city} onChange={(e) => setProfile({ ...profile, city: e.target.value })} placeholder="Ex: Douala" />
          </div>
          <div>
            <label className="label">Pays</label>
            <input className="input" value={profile.country} onChange={(e) => setProfile({ ...profile, country: e.target.value })} />
          </div>
          <div>
            <label className="label">Email (non modifiable ici)</label>
            <input className="input" value={user.email} disabled />
          </div>
        </div>
        <div>
          <button type="button" className="btn btn-primary" onClick={saveProfile} disabled={savingProfile}>
            <Save size={15} /> {savingProfile ? "Enregistrement..." : "Enregistrer mon profil"}
          </button>
        </div>
      </div>

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <div className="card form-card">
          <div className="form-card-head">
            <div style={{ display: "flex", gap: "0.8rem", alignItems: "flex-start" }}>
              <div className="form-card-icon"><Shield size={20} /></div>
              <div>
                <h2 className="form-card-title">Confidentialité</h2>
                <p className="form-card-sub">Contrôlez la visibilité de votre profil et de vos informations.</p>
              </div>
            </div>
          </div>

          <div>
            <label className="label">Visibilité du profil</label>
            <select className="select" value={privacy.profile_visibility} onChange={(e) => setPrivacy({ ...privacy, profile_visibility: e.target.value })}>
              <option value="public">Public (recommandé pour opportunités)</option>
              <option value="members">Membres Prime Job uniquement</option>
              <option value="private">Privé</option>
            </select>
          </div>

          <label className="toggle-row">
            <input type="checkbox" checked={privacy.show_email} onChange={(e) => setPrivacy({ ...privacy, show_email: e.target.checked })} />
            <span>Afficher mon email sur mon profil public</span>
          </label>
          <label className="toggle-row">
            <input type="checkbox" checked={privacy.show_phone} onChange={(e) => setPrivacy({ ...privacy, show_phone: e.target.checked })} />
            <span>Afficher mon téléphone / WhatsApp</span>
          </label>
          <label className="toggle-row">
            <input type="checkbox" checked={privacy.allow_messages} onChange={(e) => setPrivacy({ ...privacy, allow_messages: e.target.checked })} />
            <span>Autoriser les messages des autres membres</span>
          </label>
          <label className="toggle-row">
            <input type="checkbox" checked={privacy.show_online_status} onChange={(e) => setPrivacy({ ...privacy, show_online_status: e.target.checked })} />
            <span>Afficher mon statut d&apos;activité</span>
          </label>

          <div className="inline-note">
            <Lock size={15} />
            <span>Les paiements sont vérifiés côté serveur avant toute validation. Prime Job ne demande jamais votre code PIN Mobile Money.</span>
          </div>
        </div>

        <div className="card form-card">
          <div className="form-card-head">
            <div style={{ display: "flex", gap: "0.8rem", alignItems: "flex-start" }}>
              <div className="form-card-icon"><Bell size={20} /></div>
              <div>
                <h2 className="form-card-title">Notifications</h2>
                <p className="form-card-sub">Choisissez les alertes que vous souhaitez recevoir.</p>
              </div>
            </div>
          </div>

          <label className="toggle-row">
            <input type="checkbox" checked={notifs.email_notifications} onChange={(e) => setNotifs({ ...notifs, email_notifications: e.target.checked })} />
            <span>Recevoir les notifications par email</span>
          </label>
          <label className="toggle-row">
            <input type="checkbox" checked={notifs.application_updates} onChange={(e) => setNotifs({ ...notifs, application_updates: e.target.checked })} />
            <span>Mises à jour candidatures / demandes</span>
          </label>
          <label className="toggle-row">
            <input type="checkbox" checked={notifs.message_notifications} onChange={(e) => setNotifs({ ...notifs, message_notifications: e.target.checked })} />
            <span>Nouveaux messages</span>
          </label>
          <label className="toggle-row">
            <input type="checkbox" checked={notifs.payment_notifications} onChange={(e) => setNotifs({ ...notifs, payment_notifications: e.target.checked })} />
            <span>Notifications de paiement (succès/échec/en attente)</span>
          </label>
          <label className="toggle-row">
            <input type="checkbox" checked={notifs.marketing_emails} onChange={(e) => setNotifs({ ...notifs, marketing_emails: e.target.checked })} />
            <span>Conseils et actualités Prime Job</span>
          </label>

          <div style={{ marginTop: "0.6rem", padding: "0.9rem", border: "1px solid var(--border)", borderRadius: 12, background: "var(--surface-muted, #faf8ff)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem", alignItems: "center", flexWrap: "wrap" }}>
              <div>
                <p style={{ fontWeight: 600, marginBottom: 2 }}>Notifications push (cet appareil)</p>
                <p className="field-hint" style={{ margin: 0 }}>Recevez les alertes même quand l’application est fermée (navigateur compatible).</p>
              </div>
              <button type="button" className="btn btn-secondary btn-sm" onClick={enablePush} disabled={pushBusy}>
                <Bell size={14} /> {pushBusy ? "Activation..." : "Activer"}
              </button>
            </div>
            {pushStatus && <p className="field-hint" style={{ marginTop: "0.5rem" }}>{pushStatus}</p>}
          </div>

          <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap", marginTop: "auto", paddingTop: "0.4rem" }}>
            <button type="button" className="btn btn-primary" onClick={save} disabled={saving}><Save size={15} /> {saving ? "Enregistrement..." : "Enregistrer"}</button>
            <Link href="/confidentialite" className="btn btn-secondary">Politique de confidentialité</Link>
            <Link href="/paiements" className="btn btn-secondary">Paiements</Link>
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: "1rem", display: "flex", gap: "0.75rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
        <div>
          <div style={{ fontWeight: 700, display: "flex", alignItems: "center", gap: "0.4rem" }}><User size={16} /> Compte</div>
          <div style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>{user.email} · {user.role}</div>
        </div>
        <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
          <Link href="/avis" className="btn btn-secondary btn-sm">Laisser un avis</Link>
          <Link href="/confidentialite" className="btn btn-secondary btn-sm">Confidentialité</Link>
        </div>
      </div>
    </div>
  );
}
