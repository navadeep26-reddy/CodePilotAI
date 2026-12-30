import { useEffect, useState } from 'react';

export default function App() {
  const [status, setStatus] = useState('Checking backend');
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/health', { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error('Backend unavailable');
        return response.json();
      })
      .then(data => setStatus(data.status === 'ok' ? 'Backend connected' : 'Backend unavailable'))
      .catch(error => { if (error.name !== 'AbortError') setStatus('Backend unavailable'); });
    return () => controller.abort();
  }, []);
  return (
    <main>
      <header><h1>CodePilot AI</h1><p>Your AI-powered software engineering companion.</p></header>
      <section><h2>Developer workspace</h2><p role="status">{status}</p><p>Repository exploration, code review and security analysis are in development.</p></section>
    </main>
  );
}
