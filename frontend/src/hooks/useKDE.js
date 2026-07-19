import { useState, useEffect } from 'react';
import { api } from '../utils/api';

export function useFeed(date = null) {
  const [feed, setFeed] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    const fetch = date ? api.getFeedByDate(date) : api.getTodayFeed();
    fetch
      .then(data => { if (!cancelled) setFeed(data); })
      .catch(err => { 
        if (!cancelled) {
          if (err.message.includes('아직 생성되지') || err.message.includes('404')) {
            setFeed(null);
            setError(null);
          } else {
            setError(err.message);
          }
        } 
      })
      .finally(() => { if (!cancelled) setLoading(false); });

    return () => { cancelled = true; };
  }, [date]);

  return { feed, loading, error, refetch: () => setFeed(null) };
}

export function useStats() {
  const [stats, setStats] = useState(null);
  useEffect(() => {
    api.getStats().then(setStats).catch(() => {});
  }, []);
  return stats;
}

export function useSources() {
  const [sources, setSources] = useState([]);
  useEffect(() => {
    api.listSources().then(setSources).catch(() => {});
  }, []);
  return sources;
}

export function useFeeds() {
  const [feeds, setFeeds] = useState([]);
  useEffect(() => {
    api.listFeeds().then(setFeeds).catch(() => {});
  }, []);
  return feeds;
}
