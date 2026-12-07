export {};
declare global { interface Window { helpuDesktop: { getToken(): Promise<string | null>; saveToken(token: string): Promise<boolean>; clearToken(): Promise<boolean>; toggleFloating(): Promise<boolean>; platform: string; }; } }
