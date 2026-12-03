from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException
from fastapi.websockets import WebSocket
from pydantic import BaseModel
import json
import asyncio
import pandas as pd
import numpy as np
from datetime import datetime
import sys
import socket
import os
import threading
from typing import Dict, Literal, Optional
import time
from network_database import NetworkDatabase

app = FastAPI()
network_database = NetworkDatabase()

ALLOWED_FRONTEND_ORIGINS = {
    "http://127.0.0.1:8080",
    "http://localhost:8080"
}

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(ALLOWED_FRONTEND_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

# Store connected clients with their statistics
class ClientState:
    def __init__(self):
        self.total_predictions = 0
        self.total_anomalies = 0
        self.predictions_history = []
        self.last_send_time = None
        self.service_type_indices = {}
        self.current_service_idx = 0
        self.anomalies = []
        self.current_index = 0
        self.predictions = []

# Store client states
client_states: Dict[WebSocket, ClientState] = {}

# Global dataset
df = None
capture_mode = "demo"
capture_interface: Optional[str] = None
capture_error: Optional[str] = None
live_monitor = None
live_dashboard_data = {
    'total_predictions': 0,
    'total_anomalies': 0,
    'current_prediction': {
        'timestamp': '',
        'is_anomaly': 0,
        'service_type': '',
        'protocol': '',
        'risk_score': 0,
        'traffic_score': 0,
        'resource_score': 0,
        'connection_score': 0
    },
    'graph_data': [],
    'recent_anomalies': []
}


class CaptureStartRequest(BaseModel):
    interface: str


class IPRuleRequest(BaseModel):
    rule_type: Literal["blacklist", "whitelist"]
    ip_address: str


def get_capture_interfaces():
    try:
        from scapy.arch import get_windows_if_list
    except ImportError as error:
        raise HTTPException(
            status_code=503,
            detail="Scapy is missing. Install the project requirements to enable live capture."
        ) from error

    try:
        return [
            {
                'name': interface['name'],
                'description': interface.get('description') or interface['name']
            }
            for interface in get_windows_if_list()
            if interface.get('name')
            and not any(
                marker in (
                    interface['name'] + ' ' + (interface.get('description') or '')
                ).lower()
                for marker in (
                    'npcap packet driver',
                    'wfp ',
                    'qos packet scheduler',
                    'filter driver',
                    'miniport',
                    'virtualbox',
                    'wi-fi direct',
                    'loopback',
                    'kernel debugger',
                    'bluetooth',
                    'ras async',
                    'teredo',
                    'ip-https',
                    '6to4'
                )
            )
        ]
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to enumerate Npcap interfaces: {error}"
        ) from error


@app.get("/api/capture/interfaces")
def capture_interfaces():
    return get_capture_interfaces()


@app.get("/api/capture/status")
def get_capture_status():
    return {
        'mode': capture_mode,
        'interface': capture_interface,
        'error': capture_error
    }


def refresh_live_ip_rules():
    if live_monitor:
        live_monitor.set_ip_rules(network_database.get_ip_rules())


@app.get("/api/ip-rules")
def get_ip_rules():
    return network_database.get_ip_rules()


@app.post("/api/ip-rules", status_code=201)
def add_ip_rule(request: IPRuleRequest):
    try:
        created = network_database.add_ip_rule(request.rule_type, request.ip_address)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not created:
        raise HTTPException(status_code=409, detail="This IP is already in that list.")
    refresh_live_ip_rules()
    return network_database.get_ip_rules()


@app.delete("/api/ip-rules")
def delete_ip_rule(request: IPRuleRequest):
    try:
        deleted = network_database.remove_ip_rule(request.rule_type, request.ip_address)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if not deleted:
        raise HTTPException(status_code=404, detail="IP rule was not found.")
    refresh_live_ip_rules()
    return network_database.get_ip_rules()


async def publish_live_prediction(prediction: dict):
    live_dashboard_data['total_predictions'] += 1
    if prediction['is_anomaly']:
        live_dashboard_data['total_anomalies'] += 1
        live_dashboard_data['recent_anomalies'].append(prediction)
        del live_dashboard_data['recent_anomalies'][:-10]

    live_dashboard_data['current_prediction'] = prediction
    live_dashboard_data['graph_data'].append({
        'timestamp': prediction['timestamp'],
        'risk_score': prediction['risk_score']
    })
    del live_dashboard_data['graph_data'][:-50]
    await broadcast_message(live_dashboard_data.copy())


def set_capture_error(message: str):
    global capture_mode, capture_error, capture_interface, live_monitor
    capture_error = message
    capture_mode = "demo"
    capture_interface = None
    if live_monitor:
        live_monitor.stop_capture()
        live_monitor = None


@app.post("/api/capture/start")
async def start_live_capture(request: CaptureStartRequest):
    global capture_mode, capture_interface, capture_error, live_monitor

    if capture_mode == "live":
        return get_capture_status()

    interfaces = get_capture_interfaces()
    if request.interface not in {interface['name'] for interface in interfaces}:
        raise HTTPException(status_code=400, detail="Select a valid capture interface.")

    try:
        from realtime_monitor import NetworkMonitor

        loop = asyncio.get_running_loop()

        def publish_from_thread(prediction):
            loop.call_soon_threadsafe(
                lambda: asyncio.create_task(publish_live_prediction(prediction))
            )

        def report_capture_error(message):
            loop.call_soon_threadsafe(set_capture_error, message)

        monitor = await asyncio.to_thread(
            NetworkMonitor,
            on_prediction=publish_from_thread,
            on_error=report_capture_error
        )
        monitor.set_ip_rules(network_database.get_ip_rules())
    except Exception as error:
        capture_error = str(error)
        raise HTTPException(
            status_code=503,
            detail=f"Unable to initialize live capture: {error}"
        ) from error

    capture_mode = "live"
    capture_interface = request.interface
    capture_error = None
    live_monitor = monitor
    threading.Thread(
        target=monitor.start_capture,
        kwargs={'interface': request.interface},
        daemon=True
    ).start()
    return get_capture_status()


@app.post("/api/capture/stop")
def stop_live_capture():
    global capture_mode, capture_interface, capture_error, live_monitor
    if live_monitor:
        live_monitor.stop_capture()
    live_monitor = None
    capture_mode = "demo"
    capture_interface = None
    capture_error = None
    return get_capture_status()

def is_port_in_use(port: int) -> bool:
    """Check if a port is in use"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('0.0.0.0', port))
            return False
        except socket.error:
            return True

def find_available_port(start_port: int, max_attempts: int = 10) -> int:
    """Find an available port starting from start_port"""
    for port in range(start_port, start_port + max_attempts):
        if not is_port_in_use(port):
            return port
    raise RuntimeError(f"No available ports found between {start_port} and {start_port + max_attempts - 1}")

def load_dataset():
    """Load and prepare the dataset"""
    global df
    try:
        if df is None:
            dataset_path = 'combined_test_dataset.csv'
            if not os.path.exists(dataset_path):
                print(f"Error: Dataset file not found at {dataset_path}")
                sys.exit(1)
                
            print("Loading dataset...")
            df = pd.read_csv(dataset_path)
            if len(df) == 0:
                print("Error: Dataset is empty")
                sys.exit(1)
            
            print(f"Dataset loaded successfully with {len(df)} records")
            return True
    except Exception as e:
        print(f"Error loading dataset: {e}")
        sys.exit(1)

def initialize_client_indices(client_state: ClientState):
    """Initialize service type indices for a new client"""
    client_state.service_type_indices = {}
    for service_type in df['service_type'].unique():
        service_indices = df[df['service_type'] == service_type].index.tolist()
        if service_indices:
            client_state.service_type_indices[service_type] = {
                'indices': service_indices,
                'current_idx': 0
            }
    client_state.current_service_idx = 0
    print(f"\nInitialized service types for client:")
    for service_type, info in client_state.service_type_indices.items():
        print(f"- {service_type}: {len(info['indices'])} records")

async def broadcast_message(message: dict):
    """Safely broadcast a message to all connected clients"""
    disconnected_clients = set()
    
    for client in client_states.copy():
        try:
            await client.send_json(message)
        except Exception as e:
            print(f"Error sending to client: {e}")
            disconnected_clients.add(client)
    
    for client in disconnected_clients:
        try:
            del client_states[client]
        except KeyError:
            pass

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    origin = websocket.headers.get("origin")
    if origin and origin not in ALLOWED_FRONTEND_ORIGINS:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    
    # Initialize new client state
    client_states[websocket] = ClientState()
    client_state = client_states[websocket]
    
    try:
        if capture_mode == "live":
            await websocket.send_json(live_dashboard_data)

        while True:
            if capture_mode == "live":
                await asyncio.sleep(0.25)
                continue

            now = datetime.now()
            
            # Get next prediction
            prediction = get_next_prediction(client_state)
            if prediction is None:
                await asyncio.sleep(2)
                continue
            
            # Update client statistics
            client_state.total_predictions += 1
            if prediction['is_anomaly'] == 1:
                client_state.total_anomalies += 1
            
            client_state.predictions_history.append({
                'timestamp': prediction['timestamp'],
                'risk_score': prediction['risk_score']
            })
            if len(client_state.predictions_history) > 50:
                client_state.predictions_history.pop(0)
            
            # Prepare dashboard data
            dashboard_data = {
                'total_predictions': client_state.total_predictions,
                'total_anomalies': client_state.total_anomalies,
                'current_prediction': prediction,
                'graph_data': client_state.predictions_history,
                'recent_anomalies': client_state.anomalies[-10:] if client_state.anomalies else []
            }
            
            # Send data to client
            try:
                await websocket.send_json(dashboard_data)
            except Exception as e:
                break
            
            # Wait for 3 seconds before next prediction
            await asyncio.sleep(3)
            
    except Exception as e:
        pass
    finally:
        # Clean up client state when connection is closed
        if websocket in client_states:
            del client_states[websocket]

def get_next_prediction(client_state: ClientState):
    """Get the next prediction from the dataset for a specific client"""
    if df is None:
        if not load_dataset():
            return None
            
    if not client_state.service_type_indices:
        initialize_client_indices(client_state)
    
    service_types = list(client_state.service_type_indices.keys())
    if not service_types:
        return None
    
    service_type = service_types[client_state.current_service_idx]
    service_info = client_state.service_type_indices[service_type]
    
    idx = service_info['indices'][service_info['current_idx']]
    
    service_info['current_idx'] = (service_info['current_idx'] + 1) % len(service_info['indices'])
    if service_info['current_idx'] == 0:
        pass
    
    client_state.current_service_idx = (client_state.current_service_idx + 1) % len(service_types)
    
    try:
        row = df.iloc[idx]
        
        traffic_score = float(row['traffic_metrics_score'])
        resource_score = float(row['resource_usage_score'])
        connection_score = float(row['connection_state_score'])
        overall_risk = (abs(traffic_score) + abs(resource_score) + abs(connection_score)) / 3
        
        # Create prediction data
        prediction = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'is_anomaly': int(row['is_anomaly']),
            'service_type': str(row['service_type']),
            'protocol': str(row['protocol']),
            'risk_score': float(overall_risk),
            'traffic_score': float(traffic_score),
            'resource_score': float(resource_score),
            'connection_score': float(connection_score)
        }

        # If it's an anomaly, add it to the anomalies list
        if prediction['is_anomaly'] == 1:
            client_state.anomalies.append(prediction)
            # Keep only the last 100 anomalies
            if len(client_state.anomalies) > 100:
                client_state.anomalies.pop(0)

        return prediction
    except Exception as e:
        return None

if __name__ == "__main__":
    import uvicorn
    
    # Load dataset at startup
    load_dataset()
    
    # Try to find an available port
    try:
        start_port = 8000
        port = find_available_port(start_port)
        print(f"Starting WebSocket server on port {port}...")
        uvicorn.run(app, host="0.0.0.0", port=port)
    except Exception as e:
        print(f"Failed to start server: {e}")
        sys.exit(1) 