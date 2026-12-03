from scapy.all import sniff, IP, TCP, UDP
import pandas as pd
import numpy as np
import joblib
import sqlite3
import time
from collections import defaultdict
import threading
from datetime import datetime
from pathlib import Path
import xgboost as xgb
from scapy.config import conf
from scapy.arch import get_windows_if_list
from typing import Callable, Collection, Mapping, Optional
from network_database import NetworkDatabase, should_monitor_flow

# Configure Scapy for Windows
conf.use_pcap = True
conf.use_dnet = False
conf.L3socket = conf.L3socket

class NetworkMonitor:
    def __init__(
        self,
        window_size=60,
        on_prediction: Optional[Callable[[dict], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        database_path: Optional[Path] = None,
    ):
        """
        Initialize the Network Monitor
        window_size: Time window in seconds for traffic aggregation
        """
        self.window_size = window_size
        self.on_prediction = on_prediction
        self.on_error = on_error
        self.database = NetworkDatabase(database_path) if database_path else NetworkDatabase()
        self.rule_lock = threading.Lock()
        stored_rules = self.database.get_ip_rules()
        self.ip_rules = {
            "blacklist": set(stored_rules["blacklist"]),
            "whitelist": set(stored_rules["whitelist"]),
        }
        self.flow_lock = threading.Lock()
        self.flow_stats = defaultdict(lambda: {
            'bytes': 0,
            'packets': 0,
            'start_time': None,
            'last_time': None,
            'tcp_flags': set(),
            'ports': set()
        })
        
        # Load the trained models
        print("Loading models...")
        try:
            self.anomaly_model = joblib.load('anomaly_detector.joblib')
            self.service_model = joblib.load('service_classifier.joblib')
            self.service_encoder = joblib.load('service_type_encoder.joblib')
            print("Models loaded successfully!")
        except Exception as e:
            print(f"Error loading models: {e}")
            raise
        
        # Start the analysis thread
        self.running = True
        self.analysis_thread = threading.Thread(target=self._analyze_traffic)
        self.analysis_thread.daemon = True
        self.analysis_thread.start()

    def packet_callback(self, packet):
        """Process each captured packet"""
        if IP in packet:
            # Extract basic packet info
            ip_src = packet[IP].src
            ip_dst = packet[IP].dst
            with self.rule_lock:
                if not should_monitor_flow(ip_src, ip_dst, self.ip_rules):
                    return

            timestamp = time.time()
            protocol = packet[IP].proto
            length = len(packet)
            
            # Create flow key (source IP, dest IP, protocol)
            flow_key = (ip_src, ip_dst, protocol)
            
            # Update flow statistics
            with self.flow_lock:
                flow = self.flow_stats[flow_key]
                if flow['start_time'] is None:
                    flow['start_time'] = timestamp
                flow['last_time'] = timestamp
                flow['bytes'] += length
                flow['packets'] += 1
                
                # Extract additional protocol-specific information
                if TCP in packet:
                    flow['tcp_flags'].add(packet[TCP].flags)
                    flow['ports'].add(packet[TCP].sport)
                    flow['ports'].add(packet[TCP].dport)
                elif UDP in packet:
                    flow['ports'].add(packet[UDP].sport)
                    flow['ports'].add(packet[UDP].dport)
            
    def calculate_metrics(self, flow_data):
        """Calculate traffic metrics from flow data"""
        if not flow_data['packets']:
            return 0, 0, 0
        
        # Traffic metrics
        bytes_per_packet = flow_data['bytes'] / flow_data['packets']
        packet_rate = flow_data['packets'] / self.window_size
        byte_rate = flow_data['bytes'] / self.window_size
        traffic_score = np.mean([bytes_per_packet, packet_rate, byte_rate])
        
        # Resource usage metrics
        duration = flow_data['last_time'] - flow_data['start_time']
        if duration > 0:
            resource_score = len(flow_data['ports']) / duration
        else:
            resource_score = 0
        
        # Connection state metrics
        connection_score = len(flow_data['tcp_flags']) if 'tcp_flags' in flow_data else 0
        
        # Normalize scores
        traffic_score = (traffic_score - 500) / 1000  # Normalize around typical values
        resource_score = (resource_score - 0.5) / 1.0  # Normalize around typical values
        connection_score = (connection_score - 2) / 4  # Normalize around typical values
        
        return traffic_score, resource_score, connection_score

    def predict_traffic(self, features):
        """Make predictions using the trained models"""
        feature_names = ['traffic_metrics_score', 'resource_usage_score', 'connection_state_score']
        X = pd.DataFrame([features], columns=feature_names)
        
        # Predict anomaly
        anomaly_prob = self.anomaly_model.predict_proba(X)[0]
        is_anomaly = self.anomaly_model.predict(X)[0]
        
        # Predict service type
        dmatrix = xgb.DMatrix(X, feature_names=feature_names)
        service_probs = self.service_model.predict(dmatrix)[0]
        service_idx = np.argmax(service_probs)
        service_type = self.service_encoder.inverse_transform([service_idx])[0]
        
        return {
            'is_anomaly': bool(is_anomaly),
            'anomaly_probability': float(anomaly_prob[1]),
            'service_type': service_type,
            'service_probability': float(service_probs[service_idx])
        }

    def set_ip_rules(self, rules: Mapping[str, Collection[str]]) -> None:
        """Replace the active IP filters after persisted rules change."""
        with self.rule_lock:
            self.ip_rules = {
                "blacklist": set(rules["blacklist"]),
                "whitelist": set(rules["whitelist"]),
            }

    def _analyze_traffic(self):
        """Continuous traffic analysis thread"""
        while self.running:
            current_time = time.time()
            
            cutoff_time = current_time - self.window_size
            with self.flow_lock:
                active_flows = []
                for flow_key, flow_data in list(self.flow_stats.items()):
                    if flow_data['last_time'] < cutoff_time:
                        del self.flow_stats[flow_key]
                        continue
                    active_flows.append((flow_key, {
                        **flow_data,
                        'tcp_flags': set(flow_data['tcp_flags']),
                        'ports': set(flow_data['ports'])
                    }))

            # Analyze active flows
            for flow_key, flow_data in active_flows:
                # Calculate metrics
                traffic_score, resource_score, connection_score = self.calculate_metrics(flow_data)
                features = [traffic_score, resource_score, connection_score]

                # Make prediction
                result = self.predict_traffic(features)
                    
                # Log results
                timestamp = datetime.fromtimestamp(current_time).strftime('%Y-%m-%d %H:%M:%S')
                src_ip, dst_ip, proto = flow_key
                print(f"\n{timestamp} - Flow Analysis:")
                print(f"Source IP: {src_ip} -> Destination IP: {dst_ip}")
                print(f"Protocol: {proto}")
                print(f"Service Type: {result['service_type']} (Confidence: {result['service_probability']:.2%})")
                print(f"Anomaly Status: {'ANOMALY' if result['is_anomaly'] else 'NORMAL'} "
                      f"(Probability: {result['anomaly_probability']:.2%})")
                print("-" * 70)
            
                if self.on_prediction:
                    self.on_prediction({
                        'timestamp': timestamp,
                        'is_anomaly': int(result['is_anomaly']),
                        'service_type': str(result['service_type']),
                        'protocol': str(proto),
                        'source_ip': str(src_ip),
                        'destination_ip': str(dst_ip),
                        'risk_score': float(np.mean(np.abs(features))),
                        'traffic_score': float(traffic_score),
                        'resource_score': float(resource_score),
                        'connection_score': float(connection_score)
                    })
                try:
                    self.database.record_prediction({
                        'timestamp': timestamp,
                        'source_ip': str(src_ip),
                        'destination_ip': str(dst_ip),
                        'protocol': str(proto),
                        'is_anomaly': int(result['is_anomaly']),
                        'service_type': str(result['service_type']),
                        'risk_score': float(np.mean(np.abs(features))),
                        'traffic_score': float(traffic_score),
                        'resource_score': float(resource_score),
                        'connection_score': float(connection_score)
                    })
                except sqlite3.Error as error:
                    self.running = False
                    message = f"Error saving traffic prediction: {error}"
                    if self.on_error:
                        self.on_error(message)
                    else:
                        raise RuntimeError(message) from error
            
            time.sleep(1)  # Wait before next analysis

    def start_capture(self, interface=None):
        """Start capturing packets on the specified interface"""
        print(f"Starting network capture{'on interface ' + interface if interface else ''}")
        print("Press Ctrl+C to stop the capture")
        try:
            while self.running:
                sniff(
                    iface=interface,
                    prn=self.packet_callback,
                    store=False,
                    filter="ip",
                    timeout=1
                )
        except KeyboardInterrupt:
            print("\nStopping capture...")
        except Exception as e:
            if self.on_error:
                self.on_error(str(e))
            else:
                print(f"Error during capture: {e}")
                print("\nTroubleshooting tips:")
                print("1. Make sure you're running the script with administrator privileges")
                print("2. Try selecting a different network interface")
                print("3. Check if your firewall is blocking packet capture")
        finally:
            self.running = False
            if self.analysis_thread is not threading.current_thread():
                self.analysis_thread.join()

    def stop_capture(self):
        """Stop capture and the background flow analyzer."""
        self.running = False

def main():
    print("Real-time Network Traffic Analyzer")
    print("=" * 50)
    
    # Get network interface from user
    print("\nAvailable network interfaces:")
    try:
        interfaces = get_windows_if_list()
        
        for idx, iface in enumerate(interfaces):
            print(f"{idx + 1}. {iface['name']} ({iface['description']})")
        
        while True:
            try:
                choice = int(input("\nSelect interface number (or 0 for all interfaces): "))
                if choice == 0:
                    interface = None
                    break
                if 1 <= choice <= len(interfaces):
                    interface = interfaces[choice - 1]['name']
                    break
                print("Invalid choice!")
            except ValueError:
                print("Please enter a number!")
        
        # Create and start the monitor
        monitor = NetworkMonitor(window_size=60)  # 60-second analysis window
        monitor.start_capture(interface)
    except Exception as e:
        print(f"Error initializing network monitor: {e}")
        print("\nPlease make sure you're running the script with administrator privileges.")

if __name__ == "__main__":
    main() 