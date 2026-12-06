import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ClerkProvider } from "@clerk/react";
import { AuthTokenBridge } from "@/lib/session";

const appearance = {
  variables: {
    colorPrimary: "#1E6B38",
    colorPrimaryForeground: "#FFFFFF",
    colorBackground: "#FFFFFF",
    colorForeground: "#1C2D1F",
    colorBorder: "#DCE5DB",
    fontFamily: "'DM Sans Variable', 'Noto Sans Devanagari', sans-serif",
    borderRadius: "0.625rem",
  },
};

interface ClerkConfig { enabled: boolean; publishable_key: string; proxy_url: string }

export default function ClerkAuthProvider({ children, unconfigured }: {
  children: React.ReactNode;
  unconfigured: React.ReactNode;
}) {
  const navigate = useNavigate();
  const [config, setConfig] = useState<ClerkConfig | null>(null);
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const load = async (attempt = 0) => {
      try {
        const cfg = (await (await fetch("/api/clerk/config")).json()) as ClerkConfig;
        if (typeof cfg.enabled === "boolean") {
          if (!cancelled) setConfig(cfg);
          return;
        }
      } catch {
        /* retry below */
      }
      if (cancelled) return;
      if (attempt >= 20) {
        setUnavailable(true);
        return;
      }
      setTimeout(() => load(attempt + 1), 1500);
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  if (unavailable) return <p style={{ padding: 24 }}>Sign-in is unavailable right now. Refresh the page to try again.</p>;
  if (!config) return null;
  if (!config.enabled) return unconfigured;
  return (
    <ClerkProvider
      publishableKey={config.publishable_key}
      proxyUrl={config.proxy_url || undefined}
      appearance={appearance}
      routerPush={(to: string) => navigate(to)}
      routerReplace={(to: string) => navigate(to, { replace: true })}
      signInUrl="/sign-in"
      signUpUrl="/sign-up"
      signInFallbackRedirectUrl="/app"
      signUpFallbackRedirectUrl="/onboarding"
      afterSignOutUrl="/"
    >
      <AuthTokenBridge />
      {children}
    </ClerkProvider>
  );
}
