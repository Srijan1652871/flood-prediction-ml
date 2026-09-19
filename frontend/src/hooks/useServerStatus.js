// frontend/src/hooks/useServerStatus.js
import { useState, useEffect } from 'react';
import { checkServerHealth } from '../api/floodApi';

export function useServerStatus() {
  const [online, setOnline] = useState(null); // null = checking

  async function check() {
    try {
      await checkServerHealth();
      setOnline(true);
    } catch {
      setOnline(false);
    }
  }

  useEffect(() => {
    check();
    const id = setInterval(check, 30000);
    return () => clearInterval(id);
  }, []);

  return online;
}
