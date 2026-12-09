import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || 'https://auzzfpigmpmcmololuat.supabase.co';
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || '';

// If there is no client anon key, we use local storage mock auth
export const useMockAuth = !supabaseAnonKey;

class MockAuthService {
  private getUsers() {
    return JSON.parse(localStorage.getItem('mock_users') || '[]');
  }
  
  private saveUsers(users: any[]) {
    localStorage.setItem('mock_users', JSON.stringify(users));
  }

  getCurrentUser() {
    const session = localStorage.getItem('mock_session');
    return session ? JSON.parse(session) : null;
  }

  async signUp(email: string, pass: string) {
    const users = this.getUsers();
    if (users.find((u: any) => u.email === email)) {
      return { data: { user: null }, error: { message: 'User already exists.' } };
    }
    const newUser = { id: crypto.randomUUID(), email, created_at: new Date().toISOString() };
    users.push({ ...newUser, pass });
    this.saveUsers(users);
    return { data: { user: newUser }, error: null };
  }

  async signIn(email: string, pass: string) {
    const users = this.getUsers();
    const user = users.find((u: any) => u.email === email && u.pass === pass);
    if (!user) {
      return { data: { session: null }, error: { message: 'Invalid email or password.' } };
    }
    const sessionUser = { id: user.id, email: user.email };
    localStorage.setItem('mock_session', JSON.stringify(sessionUser));
    return { data: { session: { user: sessionUser } }, error: null };
  }

  async signOut() {
    localStorage.removeItem('mock_session');
    return { error: null };
  }
}

export const mockAuth = new MockAuthService();

export const supabase = !useMockAuth ? createClient(supabaseUrl, supabaseAnonKey) : null;
