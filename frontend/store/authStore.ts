import { create } from 'zustand';
import AsyncStorage from '@react-native-async-storage/async-storage';
import axios from 'axios';
import Constants from 'expo-constants';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

interface User {
  id: string;
  email: string;
  name: string;
  picture?: string;
  auth_type: string;
}

interface AuthState {
  user: User | null;
  sessionToken: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  demoLogin: () => Promise<void>;
  googleLogin: (sessionId: string) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  sessionToken: null,
  isLoading: true,
  isAuthenticated: false,

  login: async (email: string, password: string) => {
    try {
      const response = await axios.post(`${API_URL}/api/auth/login`, {
        email,
        password,
      });
      
      const { user, session_token } = response.data;
      await AsyncStorage.setItem('session_token', session_token);
      
      set({
        user,
        sessionToken: session_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      set({ isLoading: false });
      throw new Error(error.response?.data?.detail || 'Login failed');
    }
  },

  register: async (email: string, password: string, name: string) => {
    try {
      const response = await axios.post(`${API_URL}/api/auth/register`, {
        email,
        password,
        name,
      });
      
      const { user, session_token } = response.data;
      await AsyncStorage.setItem('session_token', session_token);
      
      set({
        user,
        sessionToken: session_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      set({ isLoading: false });
      throw new Error(error.response?.data?.detail || 'Registration failed');
    }
  },

  demoLogin: async () => {
    try {
      const response = await axios.post(`${API_URL}/api/auth/demo`);
      
      const { user, session_token } = response.data;
      await AsyncStorage.setItem('session_token', session_token);
      
      set({
        user,
        sessionToken: session_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      set({ isLoading: false });
      throw new Error(error.response?.data?.detail || 'Demo login failed');
    }
  },

  googleLogin: async (sessionId: string) => {
    try {
      const response = await axios.get(`${API_URL}/api/auth/session`, {
        headers: {
          'X-Session-ID': sessionId,
        },
      });
      
      const { user, session_token } = response.data;
      await AsyncStorage.setItem('session_token', session_token);
      
      set({
        user,
        sessionToken: session_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      set({ isLoading: false });
      throw new Error(error.response?.data?.detail || 'Google login failed');
    }
  },

  logout: async () => {
    try {
      const token = await AsyncStorage.getItem('session_token');
      if (token) {
        await axios.post(
          `${API_URL}/api/auth/logout`,
          {},
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );
      }
      await AsyncStorage.removeItem('session_token');
      set({
        user: null,
        sessionToken: null,
        isAuthenticated: false,
      });
    } catch (error) {
      await AsyncStorage.removeItem('session_token');
      set({
        user: null,
        sessionToken: null,
        isAuthenticated: false,
      });
    }
  },

  checkAuth: async () => {
    try {
      const token = await AsyncStorage.getItem('session_token');
      if (!token) {
        set({ isLoading: false, isAuthenticated: false });
        return;
      }
      
      const response = await axios.get(`${API_URL}/api/auth/me`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      
      set({
        user: response.data,
        sessionToken: token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error) {
      await AsyncStorage.removeItem('session_token');
      set({
        user: null,
        sessionToken: null,
        isAuthenticated: false,
        isLoading: false,
      });
    }
  },
}));
