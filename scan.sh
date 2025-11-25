#!/bin/bash

# Quick Vulnerability Scanner Script
# Usage: ./scan.sh <URL> [scan_type]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# API Configuration
API_BASE="http://localhost:5000"
TIMEOUT=300

# Check if URL provided
if [ $# -eq 0 ]; then
    echo -e "${RED}❌ Error: Please provide a URL${NC}"
    echo "Usage: ./scan.sh <URL> [scan_type]"
    echo "Scan types: owasp, custom, comprehensive"
    exit 1
fi

URL="$1"
SCAN_TYPE="${2:-owasp}"

# Validate URL format
if [[ ! "$URL" =~ ^https?:// ]]; then
    echo -e "${RED}❌ Error: URL must start with http:// or https://${NC}"
    exit 1
fi

echo -e "${BLUE}🔍 WebVuln Scanner - Quick Scan${NC}"
echo -e "${CYAN}═══════════════════════════════════${NC}"
echo -e "🎯 Target: ${YELLOW}$URL${NC}"
echo -e "🔧 Type: ${YELLOW}$SCAN_TYPE${NC}"
echo -e "⏰ Started: ${YELLOW}$(date '+%Y-%m-%d %H:%M:%S')${NC}"
echo -e "${CYAN}═══════════════════════════════════${NC}"

# Start scan
echo -e "${BLUE}🚀 Starting scan...${NC}"

SCAN_RESPONSE=$(curl -s -X POST "$API_BASE/api/scanner/start" \
    -H "Content-Type: application/json" \
    -d "{\"target_url\": \"$URL\", \"scan_type\": \"$SCAN_TYPE\"}")

# Check if scan started successfully
if ! echo "$SCAN_RESPONSE" | jq -e '.scan_id' > /dev/null 2>&1; then
    echo -e "${RED}❌ Failed to start scan:${NC}"
    echo "$SCAN_RESPONSE" | jq -r '.error // .' 2>/dev/null || echo "$SCAN_RESPONSE"
    exit 1
fi

SCAN_ID=$(echo "$SCAN_RESPONSE" | jq -r '.scan_id')
TASK_ID=$(echo "$SCAN_RESPONSE" | jq -r '.task_id')

echo -e "${GREEN}✅ Scan initiated successfully${NC}"
echo -e "📋 Scan ID: ${CYAN}$SCAN_ID${NC}"
echo -e "🏃 Task ID: ${CYAN}$TASK_ID${NC}"
echo ""

# Monitor scan progress
START_TIME=$(date +%s)
SPIN_CHARS="⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
SPIN_INDEX=0

while true; do
    # Get current status
    STATUS_RESPONSE=$(curl -s "$API_BASE/api/scanner/status/$SCAN_ID")
    
    if ! echo "$STATUS_RESPONSE" | jq -e '.status' > /dev/null 2>&1; then
        echo -e "\n${RED}❌ Error checking status${NC}"
        exit 1
    fi
    
    STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status')
    VULN_COUNT=$(echo "$STATUS_RESPONSE" | jq -r '.vulnerabilities_count')
    
    # Calculate elapsed time
    CURRENT_TIME=$(date +%s)
    ELAPSED=$((CURRENT_TIME - START_TIME))
    
    # Show spinner and progress
    SPIN_CHAR=${SPIN_CHARS:$SPIN_INDEX:1}
    SPIN_INDEX=$(( (SPIN_INDEX + 1) % ${#SPIN_CHARS} ))
    
    printf "\r${BLUE}$SPIN_CHAR Scanning... ${NC}| Status: ${YELLOW}%s${NC} | Time: ${CYAN}%ds${NC} | Vulns: ${PURPLE}%s${NC}" \
        "$STATUS" "$ELAPSED" "$VULN_COUNT"
    
    # Check if scan completed
    if [[ "$STATUS" == "completed" || "$STATUS" == "failed" ]]; then
        echo "" # New line
        break
    fi
    
    # Check timeout
    if [ $ELAPSED -gt $TIMEOUT ]; then
        echo -e "\n${RED}⏰ Scan timeout after ${TIMEOUT}s${NC}"
        exit 1
    fi
    
    sleep 1
done

# Handle scan completion
if [ "$STATUS" != "completed" ]; then
    echo -e "${RED}❌ Scan failed with status: $STATUS${NC}"
    exit 1
fi

echo -e "${GREEN}🎉 Scan completed successfully!${NC}"
echo -e "${CYAN}═══════════════════════════════════${NC}"

# Get detailed results
RESULTS=$(curl -s "$API_BASE/api/scanner/results/$SCAN_ID")

if ! echo "$RESULTS" | jq -e '.summary' > /dev/null 2>&1; then
    echo -e "${RED}❌ Error getting results${NC}"
    exit 1
fi

# Parse results
CRITICAL=$(echo "$RESULTS" | jq -r '.summary.critical')
HIGH=$(echo "$RESULTS" | jq -r '.summary.high') 
MEDIUM=$(echo "$RESULTS" | jq -r '.summary.medium')
LOW=$(echo "$RESULTS" | jq -r '.summary.low')
TOTAL=$(echo "$RESULTS" | jq -r '.summary.total')

# Display summary
echo -e "${BLUE}📊 VULNERABILITY SUMMARY:${NC}"
echo -e "   🔴 Critical: ${RED}$CRITICAL${NC}"
echo -e "   🟠 High:     ${YELLOW}$HIGH${NC}"  
echo -e "   🟡 Medium:   ${YELLOW}$MEDIUM${NC}"
echo -e "   🟢 Low:      ${GREEN}$LOW${NC}"
echo -e "   📈 Total:    ${PURPLE}$TOTAL${NC}"
echo -e "   ⏱️  Duration: ${CYAN}${ELAPSED}s${NC}"

if [ "$TOTAL" -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✅ No vulnerabilities found! Website appears secure.${NC}"
    exit 0
fi

echo ""
echo -e "${RED}🚨 VULNERABILITIES DETECTED:${NC}"
echo -e "${CYAN}═══════════════════════════════════${NC}"

# Show top 5 most critical vulnerabilities
echo "$RESULTS" | jq -r '
.vulnerabilities | 
sort_by(.severity == "CRITICAL" | not) | 
sort_by(.severity == "HIGH" | not) | 
.[0:5] | 
to_entries[] | 
"   \(.key + 1). \(.value.type) (\(.value.severity))
      📍 \(.value.url)
      💬 \(.value.description)
      🎯 Payload: \(.value.payload // "N/A")
"'

if [ "$TOTAL" -gt 5 ]; then
    echo -e "   ${YELLOW}... and $((TOTAL - 5)) more vulnerabilities${NC}"
fi

echo ""

# Risk assessment
echo -e "${BLUE}🛡️  RISK ASSESSMENT:${NC}"
if [ "$CRITICAL" -gt 0 ]; then
    echo -e "   ${RED}🚨 IMMEDIATE ACTION REQUIRED - Critical vulnerabilities found!${NC}"
elif [ "$HIGH" -gt 0 ]; then
    echo -e "   ${YELLOW}⚠️  HIGH RISK - Patch vulnerabilities soon${NC}"
elif [ "$MEDIUM" -gt 0 ]; then
    echo -e "   ${YELLOW}🟡 MEDIUM RISK - Schedule security fixes${NC}"
else
    echo -e "   ${GREEN}🟢 LOW RISK - Minor issues found${NC}"
fi

echo ""
echo -e "${BLUE}📋 NEXT STEPS:${NC}"
echo -e "   1. Generate detailed report: ${CYAN}curl -X POST $API_BASE/api/reports/generate/$SCAN_ID -H 'Content-Type: application/json' -d '{\"format\": \"html\"}' > report.html${NC}"
echo -e "   2. View results: ${CYAN}curl $API_BASE/api/scanner/results/$SCAN_ID | jq${NC}"
echo -e "   3. Get summary: ${CYAN}curl $API_BASE/api/reports/summary/$SCAN_ID${NC}"

echo -e "${CYAN}═══════════════════════════════════${NC}"
echo -e "${GREEN}✅ Scan completed. Scan ID: $SCAN_ID${NC}"