import pytest
import json
from app import create_app, db
from app.models.scan import Scan, Vulnerability

@pytest.fixture
def app():
    """Create application for testing"""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()

@pytest.fixture
def sample_scan(app):
    """Create sample scan for testing"""
    with app.app_context():
        scan = Scan(
            target_url='https://example.com',
            scan_type='comprehensive',
            status='completed'
        )
        db.session.add(scan)
        db.session.commit()
        return scan

class TestScannerAPI:
    """Test scanner API endpoints"""
    
    def test_start_scan(self, client):
        """Test starting a new scan"""
        response = client.post('/api/scanner/start', 
                             json={'target_url': 'https://example.com',
                                   'scan_type': 'owasp'})
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert 'scan_id' in data
        assert data['status'] == 'started'
    
    def test_start_scan_invalid_url(self, client):
        """Test starting scan with invalid URL"""
        response = client.post('/api/scanner/start',
                             json={'target_url': 'invalid-url'})
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_get_scan_status(self, client, sample_scan):
        """Test getting scan status"""
        response = client.get(f'/api/scanner/status/{sample_scan.id}')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['scan_id'] == sample_scan.id
        assert data['status'] == sample_scan.status
    
    def test_get_scan_status_not_found(self, client):
        """Test getting status for non-existent scan"""
        response = client.get('/api/scanner/status/non-existent-id')
        
        assert response.status_code == 404

class TestReportsAPI:
    """Test reports API endpoints"""
    
    def test_get_report_summary(self, client, sample_scan):
        """Test getting report summary"""
        response = client.get(f'/api/reports/summary/{sample_scan.id}')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'scan_info' in data
        assert 'vulnerability_count' in data