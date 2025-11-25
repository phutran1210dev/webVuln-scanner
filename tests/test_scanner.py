import pytest
from app.scanner.owasp_scanner import OWASPTopTenScanner
from app.scanner.custom_exploits import CustomExploitScanner
from app.scanner.payload_generator import PayloadGenerator

class TestOWASPScanner:
    """Test OWASP Top 10 scanner"""
    
    def test_scanner_initialization(self):
        """Test scanner initialization"""
        scanner = OWASPTopTenScanner('https://example.com')
        assert scanner.target_url == 'https://example.com'
        assert scanner.timeout == 10
    
    def test_sql_error_patterns(self):
        """Test SQL error pattern detection"""
        scanner = OWASPTopTenScanner('https://example.com')
        
        # Test positive cases
        assert scanner._check_sql_error_patterns('mysql_fetch_array() error')
        assert scanner._check_sql_error_patterns('ORA-12345: error')
        assert scanner._check_sql_error_patterns('PostgreSQL query failed')
        
        # Test negative case
        assert not scanner._check_sql_error_patterns('normal response')

class TestCustomExploitScanner:
    """Test custom exploit scanner"""
    
    def test_command_output_detection(self):
        """Test command output detection"""
        scanner = CustomExploitScanner('https://example.com')
        
        # Test positive cases
        assert scanner._check_command_output('uid=0(root) gid=0(root)')
        assert scanner._check_command_output('total 1234')
        assert scanner._check_command_output('drwxr-xr-x')
        
        # Test negative case
        assert not scanner._check_command_output('normal web page content')
    
    def test_file_inclusion_indicators(self):
        """Test file inclusion detection"""
        scanner = CustomExploitScanner('https://example.com')
        
        # Test passwd file
        assert scanner._check_file_inclusion_indicators('root:x:0:0:root:/root:/bin/bash', '../../../etc/passwd')
        
        # Test hosts file
        assert scanner._check_file_inclusion_indicators('127.0.0.1 localhost', '../../../etc/hosts')
        
        # Test negative case
        assert not scanner._check_file_inclusion_indicators('normal content', '../../../etc/passwd')

class TestPayloadGenerator:
    """Test payload generator"""
    
    def test_payload_generation(self):
        """Test payload generation"""
        generator = PayloadGenerator()
        
        # Test SQL payloads
        sql_payloads = generator.get_payloads_by_type('sql_injection')
        assert len(sql_payloads) > 0
        assert any("'" in payload for payload in sql_payloads)
        
        # Test XSS payloads
        xss_payloads = generator.get_payloads_by_type('xss')
        assert len(xss_payloads) > 0
        assert any('<script>' in payload for payload in xss_payloads)
    
    def test_random_payload_generation(self):
        """Test random payload selection"""
        generator = PayloadGenerator()
        
        # Test valid type
        payload = generator.get_random_payload('sql_injection')
        assert payload is not None
        
        # Test invalid type
        payload = generator.get_random_payload('invalid_type')
        assert payload is None
    
    def test_polyglot_payload(self):
        """Test polyglot payload generation"""
        generator = PayloadGenerator()
        
        polyglot = generator.generate_polyglot_payload()
        assert polyglot is not None
        assert len(polyglot) > 0