export {};
declare global {
  interface Window {
    helpuDesktop: {
      getToken(): Promise<string | null>;
      saveToken(token: string): Promise<boolean>;
      clearToken(): Promise<boolean>;
      clearSharedToken(): Promise<boolean>;
      toggleFloating(): Promise<boolean>;
      focusMainWindow(): Promise<boolean>;
      hideFloatingWindow(): Promise<boolean>;
      getActiveSession(): Promise<{ sessionId: number | null; mode: string }>;
      setActiveSession(session: { sessionId: number | null; mode: string }): Promise<{ sessionId: number | null; mode: string }>;
      onActiveSession(callback: (session: { sessionId: number | null; mode: string }) => void): () => void;
      getOverlayOptions(): Promise<{ pinned: boolean; opacity: number }>;
      setOverlayOptions(options: { pinned?: boolean; opacity?: number }): Promise<{ pinned: boolean; opacity: number }>;
      onOverlayOptions(callback: (options: { pinned: boolean; opacity: number }) => void): () => void;
      onAuthCleared(callback: () => void): () => void;
      platform: string;
    };
  }
}