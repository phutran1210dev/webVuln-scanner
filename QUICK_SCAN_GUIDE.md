# WebVuln Scanner - Quick Scan Tools

## Available Scripts

### 1. **check.sh** - Simple & Fast ⚡
```bash
./check.sh <URL>
```
- **Purpose**: Quick OWASP security check (< 1 minute)
- **Best for**: Daily security checks, CI/CD integration
- **Example**: `./check.sh google.com`

### 2. **scan.sh** - Detailed & Pretty 🎨
```bash
./scan.sh <URL> [scan_type]
```
- **Purpose**: Full-featured scan with beautiful output
- **Scan types**: `owasp`, `custom`, `comprehensive`
- **Best for**: Detailed security assessment
- **Example**: `./scan.sh https://example.com comprehensive`

### 3. **quick_scan.py** - Python Alternative 🐍
```bash
python3 quick_scan.py <URL> --type <scan_type>
```
- **Purpose**: Python-based scanner with JSON export
- **Requires**: `pip install requests` (or use Docker)
- **Best for**: Integration with Python workflows

## Usage Examples

### Quick Security Check
```bash
# Simple check (fastest)
./check.sh facebook.com

# Comprehensive scan (detailed)
./scan.sh https://github.com comprehensive

# Custom exploit scan
./scan.sh https://api.example.com custom
```

### CI/CD Integration
```bash
# In your CI pipeline
./check.sh $DEPLOYMENT_URL
if [ $? -ne 0 ]; then
    echo "Security issues found, failing build"
    exit 1
fi
```

### Batch Scanning
```bash
# Scan multiple URLs
for url in google.com facebook.com github.com; do
    echo "Scanning $url..."
    ./check.sh $url
    echo "---"
done
```

## Output Types

### Security Scores
- 🟢 **SECURE**: No vulnerabilities found
- 🟡 **MEDIUM RISK**: Minor issues detected
- 🟠 **HIGH RISK**: Serious vulnerabilities found
- 🔴 **CRITICAL**: Immediate action required

### Vulnerability Types
- **XSS**: Cross-Site Scripting
- **SQL Injection**: Database attacks
- **RFI**: Remote File Inclusion
- **SSTI**: Server-Side Template Injection
- **Command Injection**: OS command execution

## Advanced Usage

### Generate Reports
```bash
# After running scan, get scan ID and generate report
SCAN_ID="your-scan-id-here"
curl -X POST http://localhost:5000/api/reports/generate/$SCAN_ID \
  -H "Content-Type: application/json" \
  -d '{"format": "html"}' > security_report.html
```

### API Integration
```bash
# Get all scans
curl http://localhost:5000/api/scanner/list

# Get specific scan results  
curl http://localhost:5000/api/scanner/results/$SCAN_ID | jq

# Get scan summary
curl http://localhost:5000/api/reports/summary/$SCAN_ID
```

## Performance Guide

| Scan Type | Speed | Coverage | Use Case |
|-----------|-------|----------|----------|
| **OWASP** | ⚡ Fast (30-60s) | Basic vulnerabilities | Quick checks |
| **Custom** | 🚀 Medium (1-2min) | Advanced exploits | Deep scanning |
| **Comprehensive** | 🐌 Slow (2-5min) | Complete coverage | Full assessment |

## Troubleshooting

### Common Issues
```bash
# Scanner not running?
docker-compose ps

# API not responding?
curl http://localhost:5000/api/scanner/list

# Permissions error?
chmod +x *.sh
```

### Debug Mode
```bash
# Enable verbose output
curl -v http://localhost:5000/api/scanner/start ...

# Check Celery logs
docker-compose logs celery_worker

# Monitor with Flower
open http://localhost:5555
```

## Integration Examples

### Slack Notification
```bash
#!/bin/bash
RESULT=$(./check.sh $1)
if echo "$RESULT" | grep -q "CRITICAL\|HIGH RISK"; then
    curl -X POST -H 'Content-type: application/json' \
        --data "{\"text\":\"🚨 Security Alert: $RESULT\"}" \
        $SLACK_WEBHOOK_URL
fi
```

### GitHub Actions
```yaml
- name: Security Scan
  run: |
    ./check.sh ${{ env.DEPLOY_URL }}
    if [ $? -ne 0 ]; then
      echo "::error::Security vulnerabilities detected"
      exit 1
    fi
```

---

**Happy Scanning! 🔐**

For more help: `./scan.sh --help` or check the full API documentation.