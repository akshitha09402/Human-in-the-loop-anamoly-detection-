import { useState, useEffect, useCallback } from 'react';

interface PredictionData {
  timestamp: string;
  is_anomaly: number;
  service_type: string;
  protocol: string;
  risk_score: number;
  traffic_score: number;
  resource_score: number;
  connection_score: number;
}

interface DashboardData {
  total_predictions: number;
  total_anomalies: number;
  current_prediction: PredictionData;
  graph_data: Array<{
    timestamp: string;
    risk_score: number;
  }>;
}

const useWebSocket = () => {
  const [socket, setSocket] = useState<WebSocket | null>(null);
  const [dashboardData, setDashboardData] = useState<DashboardData>({
    total_predictions: 0,
    total_anomalies: 0,
    current_prediction: {
      timestamp: '',
      is_anomaly: 0,
      service_type: '',
      protocol: '',
      risk_score: 0,
      traffic_score: 0,
      resource_score: 0,
      connection_score: 0
    },
    graph_data: []
  });

  const connect = useCallback(() => {
    const ws = new WebSocket('ws://localhost:8000/ws');

    ws.onopen = () => {
      console.log('Connected to WebSocket');
    };

    ws.onmessage = (event) => {
      const data: DashboardData = JSON.parse(event.data);
      setDashboardData(data);
    };

    ws.onclose = () => {
      console.log('Disconnected from WebSocket');
      // Attempt to reconnect after 3 seconds
      setTimeout(connect, 3000);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      ws.close();
    };

    setSocket(ws);
  }, []);

  useEffect(() => {
    connect();

    return () => {
      if (socket) {
        socket.close();
      }
    };
  }, [connect]);

  return dashboardData;
};

export default useWebSocket; 