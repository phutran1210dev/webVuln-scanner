import requests
import json
from config import Config
import logging

logger = logging.getLogger(__name__)

class BugcrowdIntegration:
    """Integration with Bugcrowd bug bounty platform"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or Config.BUGCROWD_API_KEY
        self.base_url = 'https://api.bugcrowd.com'
        self.session = requests.Session()
        
        if self.api_key:
            self.session.headers.update({
                'Authorization': f'Token {self.api_key}',
                'Content-Type': 'application/json'
            })
    
    def submit_report(self, program_code, title, description, vulnerability_data, severity='P3'):
        """Submit a vulnerability report to Bugcrowd"""
        try:
            if not self.api_key:
                return {'success': False, 'error': 'Bugcrowd API key not configured'}
            
            # Prepare submission data
            submission_data = {
                'title': title,
                'description': self._format_description(description, vulnerability_data),
                'priority': severity,
                'category': self._map_vulnerability_category(vulnerability_data.vulnerability_type),
                'proof_of_concept': vulnerability_data.payload or 'See description for details',
                'impact': self._generate_impact_statement(vulnerability_data),
                'remediation_advice': vulnerability_data.remediation or self._get_default_remediation(vulnerability_data.vulnerability_type)
            }
            
            response = self.session.post(
                f"{self.base_url}/programs/{program_code}/submissions",
                data=json.dumps(submission_data)
            )
            
            if response.status_code in [200, 201]:
                submission_info = response.json()
                return {
                    'success': True,
                    'submission_id': submission_info.get('id')
                }
            else:
                logger.error(f"Bugcrowd submission failed: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': f"Submission failed with status {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Bugcrowd submission error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def list_programs(self):
        """List available Bugcrowd programs"""
        try:
            if not self.api_key:
                return {'success': False, 'error': 'Bugcrowd API key not configured'}
            
            response = self.session.get(f"{self.base_url}/programs")
            
            if response.status_code == 200:
                programs_data = response.json()
                programs = []
                
                for program in programs_data.get('programs', []):
                    programs.append({
                        'code': program['code'],
                        'name': program['name'],
                        'accepts_submissions': program.get('accepts_submissions', False)
                    })
                
                return {'success': True, 'programs': programs}
            else:
                return {
                    'success': False,
                    'error': f"Failed to fetch programs: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Bugcrowd programs fetch error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_report_status(self, submission_id):
        """Get status of a submitted report"""
        try:
            if not self.api_key:
                return {'success': False, 'error': 'Bugcrowd API key not configured'}
            
            response = self.session.get(f"{self.base_url}/submissions/{submission_id}")
            
            if response.status_code == 200:
                submission_data = response.json()
                
                return {
                    'success': True,
                    'status': submission_data.get('state'),
                    'details': {
                        'title': submission_data.get('title'),
                        'priority': submission_data.get('priority'),
                        'submitted_at': submission_data.get('submitted_at'),
                        'updated_at': submission_data.get('updated_at')
                    }
                }
            else:
                return {
                    'success': False,
                    'error': f"Failed to fetch submission status: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Bugcrowd status check error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def _format_description(self, description, vulnerability_data):
        """Format vulnerability description for Bugcrowd"""
        formatted = f"{description}\n\n"
        formatted += f"**Vulnerability Details:**\n"
        formatted += f"- Type: {vulnerability_data.vulnerability_type}\n"
        formatted += f"- Severity: {vulnerability_data.severity}\n"
        formatted += f"- Affected URL: {vulnerability_data.url}\n"
        
        if vulnerability_data.payload:
            formatted += f"- Payload Used: `{vulnerability_data.payload}`\n"
        
        if vulnerability_data.technical_details:
            formatted += f"\n**Technical Analysis:**\n{vulnerability_data.technical_details}\n"
        
        return formatted
    
    def _map_vulnerability_category(self, vulnerability_type):
        """Map vulnerability types to Bugcrowd categories"""
        category_mapping = {
            'SQL Injection': 'server_side_injection',
            'Cross-Site Scripting (XSS)': 'cross_site_scripting',
            'Command Injection': 'server_side_injection',
            'Local File Inclusion': 'server_side_injection',
            'Remote File Inclusion': 'server_side_injection',
            'XXE Injection': 'server_side_injection',
            'LDAP Injection': 'server_side_injection',
            'Server-Side Template Injection': 'server_side_injection',
            'Directory Traversal': 'server_side_injection',
            'Security Misconfiguration': 'server_configuration',
            'Weak Authentication': 'authentication',
            'Insecure Deserialization': 'server_side_injection'
        }
        
        return category_mapping.get(vulnerability_type, 'other')
    
    def _generate_impact_statement(self, vulnerability_data):
        """Generate impact statement based on vulnerability type"""
        impact_templates = {
            'SQL Injection': 'Successful exploitation could lead to unauthorized database access, data theft, or data manipulation.',
            'Cross-Site Scripting (XSS)': 'Could allow attackers to steal user sessions, perform actions on behalf of users, or deface the website.',
            'Command Injection': 'May allow attackers to execute arbitrary commands on the server, potentially leading to full system compromise.',
            'Local File Inclusion': 'Could expose sensitive server files, configuration data, or source code.',
            'Remote File Inclusion': 'May allow execution of malicious code from external sources.',
        }
        
        return impact_templates.get(
            vulnerability_data.vulnerability_type,
            'This vulnerability could potentially compromise application security and user data.'
        )
    
    def _get_default_remediation(self, vulnerability_type):
        """Get default remediation advice for vulnerability types"""
        remediation_advice = {
            'SQL Injection': 'Use parameterized queries, input validation, and principle of least privilege for database access.',
            'Cross-Site Scripting (XSS)': 'Implement proper output encoding, input validation, and Content Security Policy (CSP).',
            'Command Injection': 'Avoid system calls with user input, use safe APIs, and implement strict input validation.',
            'Local File Inclusion': 'Validate file paths, use whitelisting, and avoid user-controllable file operations.',
            'Remote File Inclusion': 'Disable remote file inclusion, validate URLs, and use whitelisting for allowed resources.',
        }
        
        return remediation_advice.get(
            vulnerability_type,
            'Implement proper input validation, output encoding, and security controls.'
        )