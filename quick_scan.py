#!/usr/bin/env python3
"""
Quick Vulnerability Scanner Script
Usage: python quick_scan.py <URL> [scan_type]
Scan types: owasp, custom, comprehensive (default: owasp)
"""

import sys
import time
import json
import requests
import argparse
from datetime import datetime

class QuickScanner:
    def __init__(self, api_base="http://localhost:5000"):
        self.api_base = api_base
        
    def scan_url(self, url, scan_type="owasp", timeout=300):
        """
        Perform quick vulnerability scan on URL
        """
        print(f"🔍 Starting {scan_type.upper()} scan on: {url}")
        print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("─" * 60)
        
        # Start scan
        try:
            response = requests.post(
                f"{self.api_base}/api/scanner/start",
                json={"target_url": url, "scan_type": scan_type},
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code != 200:
                print(f"❌ Error starting scan: {response.text}")
                return None
                
            scan_data = response.json()
            scan_id = scan_data["scan_id"]
            
            print(f"✅ Scan initiated successfully")
            print(f"📋 Scan ID: {scan_id}")
            print(f"🏃 Task ID: {scan_data['task_id']}")
            print("─" * 60)
            
        except Exception as e:
            print(f"❌ Failed to start scan: {e}")
            return None
        
        # Monitor scan progress
        start_time = time.time()
        dots = 0
        
        while True:
            try:
                # Check status
                status_response = requests.get(f"{self.api_base}/api/scanner/status/{scan_id}")
                
                if status_response.status_code != 200:
                    print(f"❌ Error checking status: {status_response.text}")
                    break
                    
                status_data = status_response.json()
                status = status_data["status"]
                vuln_count = status_data["vulnerabilities_count"]
                
                # Show progress
                elapsed = int(time.time() - start_time)
                dots = (dots + 1) % 4
                progress_dots = "." * dots + " " * (3 - dots)
                
                print(f"\r🔄 Scanning{progress_dots} | Status: {status.upper()} | Time: {elapsed}s | Vulns: {vuln_count}", end="", flush=True)
                
                if status in ["completed", "failed"]:
                    print()  # New line
                    break
                    
                if elapsed > timeout:
                    print(f"\n⏰ Scan timeout after {timeout}s")
                    return None
                    
                time.sleep(2)
                
            except KeyboardInterrupt:
                print(f"\n🛑 Scan interrupted by user")
                return None
            except Exception as e:
                print(f"\n❌ Error monitoring scan: {e}")
                return None
        
        # Get final results
        if status == "completed":
            return self.get_results(scan_id, elapsed)
        else:
            print(f"❌ Scan failed with status: {status}")
            return None
    
    def get_results(self, scan_id, elapsed_time):
        """
        Get and display scan results
        """
        try:
            # Get detailed results
            results_response = requests.get(f"{self.api_base}/api/scanner/results/{scan_id}")
            
            if results_response.status_code != 200:
                print(f"❌ Error getting results: {results_response.text}")
                return None
                
            results = results_response.json()
            
            # Display results
            print("─" * 60)
            print("🎯 SCAN COMPLETED SUCCESSFULLY")
            print("─" * 60)
            
            # Summary
            summary = results["summary"]
            total_vulns = summary["total"]
            
            print(f"📊 VULNERABILITY SUMMARY:")
            print(f"   🔴 Critical: {summary['critical']}")
            print(f"   🟠 High:     {summary['high']}")
            print(f"   🟡 Medium:   {summary['medium']}")
            print(f"   🟢 Low:      {summary['low']}")
            print(f"   📈 Total:    {total_vulns}")
            print(f"   ⏱️  Duration: {elapsed_time}s")
            
            if total_vulns == 0:
                print("\n✅ No vulnerabilities found! Website appears secure.")
                return results
                
            print("\n🚨 VULNERABILITIES DETECTED:")
            print("─" * 60)
            
            # Group by severity
            vulns_by_severity = {
                "CRITICAL": [],
                "HIGH": [],
                "MEDIUM": [],
                "LOW": []
            }
            
            for vuln in results["vulnerabilities"]:
                vulns_by_severity[vuln["severity"]].append(vuln)
            
            # Display vulnerabilities
            severity_icons = {
                "CRITICAL": "🔴",
                "HIGH": "🟠", 
                "MEDIUM": "🟡",
                "LOW": "🟢"
            }
            
            for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
                vulns = vulns_by_severity[severity]
                if vulns:
                    print(f"\n{severity_icons[severity]} {severity} SEVERITY ({len(vulns)} found):")
                    
                    for i, vuln in enumerate(vulns, 1):
                        print(f"   {i}. {vuln['type']}")
                        print(f"      📍 URL: {vuln['url']}")
                        print(f"      💬 Description: {vuln['description']}")
                        if vuln['payload']:
                            print(f"      🎯 Payload: {vuln['payload']}")
                        print()
            
            # Risk assessment
            print("🛡️  RISK ASSESSMENT:")
            if summary['critical'] > 0:
                print("   🚨 IMMEDIATE ACTION REQUIRED - Critical vulnerabilities found!")
            elif summary['high'] > 0:
                print("   ⚠️  HIGH RISK - Patch vulnerabilities soon")
            elif summary['medium'] > 0:
                print("   🟡 MEDIUM RISK - Schedule security fixes")
            else:
                print("   🟢 LOW RISK - Minor issues found")
                
            # Recommendations
            print(f"\n📋 NEXT STEPS:")
            print(f"   1. Review detailed HTML report")
            print(f"   2. Prioritize fixes by severity")
            print(f"   3. Implement security patches")
            print(f"   4. Re-scan after fixes")
            
            print("─" * 60)
            
            return results
            
        except Exception as e:
            print(f"❌ Error processing results: {e}")
            return None

def main():
    parser = argparse.ArgumentParser(description="Quick vulnerability scanner for websites")
    parser.add_argument("url", help="Target URL to scan")
    parser.add_argument("--type", choices=["owasp", "custom", "comprehensive"], 
                       default="owasp", help="Scan type (default: owasp)")
    parser.add_argument("--timeout", type=int, default=300, 
                       help="Scan timeout in seconds (default: 300)")
    parser.add_argument("--api", default="http://localhost:5000", 
                       help="API base URL (default: http://localhost:5000)")
    
    args = parser.parse_args()
    
    # Validate URL
    if not args.url.startswith(('http://', 'https://')):
        print("❌ Error: URL must start with http:// or https://")
        sys.exit(1)
    
    # Create scanner and run
    scanner = QuickScanner(args.api)
    results = scanner.scan_url(args.url, args.type, args.timeout)
    
    if results is None:
        sys.exit(1)
    
    # Save results to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    domain = args.url.replace("http://", "").replace("https://", "").replace("/", "_")
    filename = f"scan_{domain}_{timestamp}.json"
    
    try:
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"💾 Results saved to: {filename}")
    except Exception as e:
        print(f"⚠️  Could not save results: {e}")

if __name__ == "__main__":
    main()