import { Component, createContext, useContext } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api";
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
const Availability = createContext(false);
export const useClerkAvailable = () => useContext(Availability);
const Status = createContext({loading:false, retry:()=>{}});
export const useSignInStatus = () => useContext(Status);

class SignInBoundary extends Component<{children:React.ReactNode;fallback:React.ReactNode},{failed:boolean}> {
  state={failed:false};
  static getDerivedStateFromError(){return {failed:true};}
  render(){return this.state.failed ? this.props.fallback : this.props.children;}
}

export default function ClerkAuthProvider({ children }: {
  children: React.ReactNode;
}) {
  const navigate = useNavigate();
  const cfg = useQuery({ queryKey: ["clerk-config"], queryFn: () => apiGet<ClerkConfig>("/clerk/config"), retry: false, staleTime: 60_000 });
  const config = cfg.data;
  const fallback=<Status.Provider value={{loading:cfg.isPending,retry:()=>{void cfg.refetch();}}}><Availability.Provider value={false}>{children}</Availability.Provider></Status.Provider>;
  // Public pages render even if the identity service or backend is unavailable.
  if (!config?.enabled || cfg.isError) return fallback;
  return (
    <SignInBoundary fallback={fallback}>
    <Availability.Provider value={true}>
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
      <AuthTokenBridge>{children}</AuthTokenBridge>
    </ClerkProvider>
    </Availability.Provider>
    </SignInBoundary>
  );
}
