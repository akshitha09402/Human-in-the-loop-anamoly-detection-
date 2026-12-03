import { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';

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

interface WebSocketContextType {
  dashboardData: DashboardData;
  isConnected: boolean;
  reconnect: () => void;
  historicalData: PredictionData[];
  clearHistory: () => void;
}

const WebSocketContext = createContext<WebSocketContextType | undefined>(undefined);

const initialDashboardData: DashboardData = {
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
};

export function WebSocketProvider({ children }: { children: ReactNode }) {
  const [socket, setSocket] = useState<WebSocket | null>(null);
  const [dashboardData, setDashboardData] = useState<DashboardData>(initialDashboardData);
  const [isConnected, setIsConnected] = useState(false);
  const [historicalData, setHistoricalData] = useState<PredictionData[]>([]);

  const connect = useCallback(() => {
    const ws = new WebSocket('ws://localhost:8000/ws');

    ws.onopen = () => {
      console.log('Connected to WebSocket');
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      const data: DashboardData = JSON.parse(event.data);
      setDashboardData(data);
      
      // Add current prediction to historical data
      if (data.current_prediction) {
        setHistoricalData(prev => [...prev, data.current_prediction]);
      }
    };

    ws.onclose = () => {
      console.log('Disconnected from WebSocket');
      setIsConnected(false);
      // Attempt to reconnect after 3 seconds
      setTimeout(connect, 3000);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setIsConnected(false);
      ws.close();
    };

    setSocket(ws);
  }, []);

  const reconnect = useCallback(() => {
    if (socket) {
      socket.close();
    }
    connect();
  }, [socket, connect]);

  const clearHistory = useCallback(() => {
    setHistoricalData([]);
  }, []);

  useEffect(() => {
    connect();

    return () => {
      if (socket) {
        socket.close();
      }
    };
  }, [connect]);

  return (
    <WebSocketContext.Provider value={{ 
      dashboardData, 
      isConnected, 
      reconnect,
      historicalData,
      clearHistory
    }}>
      {children}
    </WebSocketContext.Provider>
  );
}

export function useWebSocket() {
  const context = useContext(WebSocketContext);
  if (context === undefined) {
    throw new Error('useWebSocket must be used within a WebSocketProvider');
  }
  return context;
} 