from .owasp_scanner import OWASPTopTenScanner
from .custom_exploits import CustomExploitScanner
from .payload_generator import PayloadGenerator
import logging

logger = logging.getLogger(__name__)

class WebVulnScanner:
    """Main scanner class that orchestrates all vulnerability scans"""
    
    def __init__(self, target_url, scan_config=None):
        self.target_url = target_url
        self.scan_config = scan_config or {}
        self.owasp_scanner = OWASPTopTenScanner(target_url)
        self.custom_scanner = CustomExploitScanner(target_url)
        self.payload_generator = PayloadGenerator()
        self.results = []
    
    def run_owasp_scan(self):
        """Run OWASP Top 10 vulnerability scan"""
        logger.info(f"Starting OWASP Top 10 scan for {self.target_url}")
        return self.owasp_scanner.run_full_scan()
    
    def run_custom_scan(self):
        """Run custom exploit scan"""
        logger.info(f"Starting custom exploit scan for {self.target_url}")
        return self.custom_scanner.run_custom_scan()
    
    def run_comprehensive_scan(self):
        """Run both OWASP and custom scans"""
        logger.info(f"Starting comprehensive scan for {self.target_url}")
        
        all_vulnerabilities = []
        
        # Run OWASP scan
        try:
            owasp_vulns = self.run_owasp_scan()
            all_vulnerabilities.extend(owasp_vulns)
            logger.info(f"OWASP scan completed: {len(owasp_vulns)} vulnerabilities found")
        except Exception as e:
            logger.error(f"OWASP scan failed: {e}")
        
        # Run custom scan
        try:
            custom_vulns = self.run_custom_scan()
            all_vulnerabilities.extend(custom_vulns)
            logger.info(f"Custom scan completed: {len(custom_vulns)} vulnerabilities found")
        except Exception as e:
            logger.error(f"Custom scan failed: {e}")
        
        # Deduplicate and prioritize results
        self.results = self._process_results(all_vulnerabilities)
        
        logger.info(f"Comprehensive scan completed: {len(self.results)} total vulnerabilities")
        return self.results
    
    def _process_results(self, vulnerabilities):
        """Process and deduplicate scan results"""
        # Remove duplicates based on type and URL
        seen = set()
        processed = []
        
        for vuln in vulnerabilities:
            key = (vuln['type'], vuln['url'])
            if key not in seen:
                seen.add(key)
                processed.append(vuln)
        
        # Sort by severity
        severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
        processed.sort(key=lambda x: severity_order.get(x['severity'], 4))
        
        return processed
    
    def generate_summary(self):
        """Generate scan summary statistics"""
        if not self.results:
            return {"total": 0, "by_severity": {}}
        
        summary = {
            "total": len(self.results),
            "by_severity": {},
            "by_type": {}
        }
        
        for vuln in self.results:
            severity = vuln['severity']
            vuln_type = vuln['type']
            
            summary['by_severity'][severity] = summary['by_severity'].get(severity, 0) + 1
            summary['by_type'][vuln_type] = summary['by_type'].get(vuln_type, 0) + 1
        
        return summary