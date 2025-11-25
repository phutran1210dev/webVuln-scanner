from .base import BaseScanner
import re
from urllib.parse import urljoin
import logging

logger = logging.getLogger(__name__)

class OWASPTopTenScanner(BaseScanner):
    """Scanner for OWASP Top 10 vulnerabilities"""
    
    def scan_sql_injection(self):
        """A01:2021 – Broken Access Control / SQL Injection"""
        vulnerabilities = []
        
        # Common SQL injection payloads
        payloads = [
            "' OR '1'='1",
            "' UNION SELECT NULL--",
            "'; DROP TABLE users--",
            "' OR 1=1--",
            "admin'--",
            "' OR 'x'='x",
        ]
        
        # Test GET parameters
        for payload in payloads:
            test_url = f"{self.target_url}?id={payload}"
            response = self.make_request(test_url)
            
            if response and self._check_sql_error_patterns(response.text):
                vulnerabilities.append({
                    'type': 'SQL Injection',
                    'severity': 'HIGH',
                    'url': test_url,
                    'payload': payload,
                    'description': 'Potential SQL injection vulnerability detected'
                })
        
        return vulnerabilities
    
    def scan_xss(self):
        """A03:2021 – Injection (XSS)"""
        vulnerabilities = []
        
        xss_payloads = [
            '<script>alert("XSS")</script>',
            '"><script>alert(1)</script>',
            'javascript:alert("XSS")',
            '<img src=x onerror=alert("XSS")>',
            '<svg onload=alert("XSS")>',
        ]
        
        for payload in xss_payloads:
            # Test in URL parameters
            test_url = f"{self.target_url}?search={payload}"
            response = self.make_request(test_url)
            
            if response and payload in response.text:
                vulnerabilities.append({
                    'type': 'Cross-Site Scripting (XSS)',
                    'severity': 'MEDIUM',
                    'url': test_url,
                    'payload': payload,
                    'description': 'Reflected XSS vulnerability detected'
                })
        
        return vulnerabilities
    
    def scan_security_misconfiguration(self):
        """A05:2021 – Security Misconfiguration"""
        vulnerabilities = []
        
        # Check for sensitive files/directories
        sensitive_paths = [
            '/admin',
            '/.env',
            '/config.php',
            '/phpinfo.php',
            '/.git/',
            '/backup/',
            '/wp-admin/',
            '/debug.log',
        ]
        
        for path in sensitive_paths:
            test_url = urljoin(self.target_url, path)
            response = self.make_request(test_url)
            
            if response and response.status_code == 200:
                vulnerabilities.append({
                    'type': 'Security Misconfiguration',
                    'severity': 'MEDIUM',
                    'url': test_url,
                    'description': f'Sensitive path accessible: {path}'
                })
        
        return vulnerabilities
    
    def scan_insecure_deserialization(self):
        """A08:2021 – Software and Data Integrity Failures"""
        vulnerabilities = []
        
        # Check for serialization endpoints
        serialization_indicators = [
            'pickle',
            'serialize',
            'unserialize',
            'java.io.Serializable',
        ]
        
        response = self.make_request(self.target_url)
        if response:
            content = response.text.lower()
            for indicator in serialization_indicators:
                if indicator in content:
                    vulnerabilities.append({
                        'type': 'Insecure Deserialization',
                        'severity': 'HIGH',
                        'url': self.target_url,
                        'description': f'Potential insecure deserialization detected: {indicator}'
                    })
        
        return vulnerabilities
    
    def scan_broken_authentication(self):
        """A07:2021 – Identification and Authentication Failures"""
        vulnerabilities = []
        
        # Check for weak login endpoints
        login_paths = ['/login', '/admin', '/signin', '/auth']
        
        for path in login_paths:
            test_url = urljoin(self.target_url, path)
            response = self.make_request(test_url)
            
            if response and response.status_code == 200:
                # Test for weak credentials
                weak_creds = [
                    ('admin', 'admin'),
                    ('admin', 'password'),
                    ('root', 'root'),
                    ('test', 'test'),
                ]
                
                for username, password in weak_creds:
                    login_response = self.make_request(
                        test_url, 
                        method='POST',
                        data={'username': username, 'password': password}
                    )
                    
                    if login_response and 'success' in login_response.text.lower():
                        vulnerabilities.append({
                            'type': 'Weak Authentication',
                            'severity': 'HIGH',
                            'url': test_url,
                            'description': f'Weak credentials accepted: {username}:{password}'
                        })
        
        return vulnerabilities
    
    def _check_sql_error_patterns(self, content):
        """Check for SQL error patterns in response"""
        error_patterns = [
            r"mysql_fetch_array",
            r"ORA-\d+",
            r"Microsoft OLE DB Provider",
            r"PostgreSQL query failed",
            r"SQLite error",
            r"syntax error.*mysql",
        ]
        
        for pattern in error_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        return False
    
    def run_full_scan(self):
        """Run all OWASP Top 10 scans"""
        all_vulnerabilities = []
        
        scan_methods = [
            self.scan_sql_injection,
            self.scan_xss,
            self.scan_security_misconfiguration,
            self.scan_insecure_deserialization,
            self.scan_broken_authentication,
        ]
        
        for scan_method in scan_methods:
            try:
                vulnerabilities = scan_method()
                all_vulnerabilities.extend(vulnerabilities)
            except Exception as e:
                logger.error(f"Error in {scan_method.__name__}: {e}")
        
        return all_vulnerabilities