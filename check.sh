#!/bin/bash

# Simple URL Security Checker
# Usage: ./check.sh <URL>

# Check if URL provided
if [ $# -eq 0 ]; then
    echo "Usage: ./check.sh <URL>"
    echo "Example: ./check.sh https://example.com"
    exit 1
fi

URL="$1"

# Quick validation
if [[ ! "$URL" =~ ^https?:// ]]; then
    URL="https://$URL"
fi

echo "🔍 Quick security check for: $URL"
echo "Starting scan..."

# Start OWASP scan (fastest)
RESPONSE=$(curl -s -X POST "http://localhost:5000/api/scanner/start" \
    -H "Content-Type: application/json" \
    -d "{\"target_url\": \"$URL\", \"scan_type\": \"owasp\"}")

SCAN_ID=$(echo "$RESPONSE" | jq -r '.scan_id' 2>/dev/null)

if [ "$SCAN_ID" == "null" ] || [ -z "$SCAN_ID" ]; then
    echo "❌ Failed to start scan"
    echo "$RESPONSE"
    exit 1
fi

echo "✅ Scan started (ID: $SCAN_ID)"

# Wait for completion (max 60s for OWASP)
for i in {1..60}; do
    STATUS=$(curl -s "http://localhost:5000/api/scanner/status/$SCAN_ID" | jq -r '.status')
    
    if [ "$STATUS" == "completed" ]; then
        echo "✅ Scan completed!"
        break
    elif [ "$STATUS" == "failed" ]; then
        echo "❌ Scan failed"
        exit 1
    fi
    
    printf "."
    sleep 1
done

echo ""

# Get results
RESULTS=$(curl -s "http://localhost:5000/api/scanner/results/$SCAN_ID")
TOTAL=$(echo "$RESULTS" | jq -r '.summary.total')
CRITICAL=$(echo "$RESULTS" | jq -r '.summary.critical')
HIGH=$(echo "$RESULTS" | jq -r '.summary.high')

echo "📊 Security Score:"
if [ "$TOTAL" -eq 0 ]; then
    echo "🟢 SECURE - No vulnerabilities found"
elif [ "$CRITICAL" -gt 0 ]; then
    echo "🔴 CRITICAL - $CRITICAL critical vulnerabilities found!"
elif [ "$HIGH" -gt 0 ]; then
    echo "🟠 HIGH RISK - $HIGH high-risk vulnerabilities found!"
else
    echo "🟡 MEDIUM RISK - Some issues found"
fi

echo "Total vulnerabilities: $TOTAL"

if [ "$TOTAL" -gt 0 ]; then
    echo ""
    echo "Top vulnerabilities:"
    echo "$RESULTS" | jq -r '.vulnerabilities[:3][] | "• \(.type) (\(.severity))"'
    
    if [ "$TOTAL" -gt 3 ]; then
        echo "... and $((TOTAL - 3)) more"
    fi
fi

echo ""
echo "Full report: curl http://localhost:5000/api/scanner/results/$SCAN_ID"