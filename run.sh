#!/bin/bash

# Honeypot Project Launch Script
# This script starts both the Flask backend and React frontend

echo "🍯 Starting Honeypot Monitoring System..."
echo "======================================"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to free a port if in use
free_port() {
    local port=$1
    pid=$(lsof -ti :$port)
    if [ ! -z "$pid" ]; then
        echo -e "${YELLOW}⚠️  Port $port is in use by PID $pid. Killing it...${NC}"
        kill -9 $pid
        sleep 1
    fi
}

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}🛑 Shutting down services...${NC}"
    
    # Kill Flask server
    if [ ! -z "$FLASK_PID" ]; then
        echo "Stopping Flask server (PID: $FLASK_PID)..."
        kill $FLASK_PID 2>/dev/null
        wait $FLASK_PID 2>/dev/null
    fi
    
    # Kill React server
    if [ ! -z "$REACT_PID" ]; then
        echo "Stopping React server (PID: $REACT_PID)..."
        kill $REACT_PID 2>/dev/null
        wait $REACT_PID 2>/dev/null
    fi
    
    # Kill honeypot server if running separately
    pkill -f "honeypot.py" 2>/dev/null
    
    echo -e "${GREEN}✅ All services stopped successfully${NC}"
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM

# Check prerequisites
echo -e "${BLUE}🔍 Checking prerequisites...${NC}"

if ! command_exists python3; then
    echo -e "${RED}❌ Python 3 is required but not installed${NC}"
    exit 1
fi

if ! command_exists npm; then
    echo -e "${RED}❌ npm is required but not installed${NC}"
    exit 1
fi

if ! command_exists node; then
    echo -e "${RED}❌ Node.js is required but not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Prerequisites check passed${NC}"

# Free ports if needed
echo -e "${BLUE}🔌 Checking port availability...${NC}"
free_port 5000
free_port 3000
echo -e "${GREEN}✅ Ports are available${NC}"

# Check and install Python dependencies
echo -e "${BLUE}📦 Checking Python dependencies...${NC}"

if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}❌ requirements.txt not found${NC}"
    exit 1
fi

python3 -c "import flask, flask_socketio, sqlite3" 2>/dev/null
if [ $? -ne 0 ]; then
    echo -e "${YELLOW}⚠️  Installing Python dependencies...${NC}"
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ Failed to install Python dependencies${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}✅ Python dependencies ready${NC}"

# Check and install Node.js dependencies
echo -e "${BLUE}📦 Checking Node.js dependencies...${NC}"

cd ui
if [ ! -d "node_modules" ] || [ ! -f "package-lock.json" ]; then
    echo -e "${YELLOW}⚠️  Installing Node.js dependencies...${NC}"
    npm install
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ Failed to install Node.js dependencies${NC}"
        exit 1
    fi
fi
cd ..

echo -e "${GREEN}✅ Node.js dependencies ready${NC}"

# Initialize database if needed
echo -e "${BLUE}🗄️  Initializing database...${NC}"

if [ ! -f "honeypot.db" ]; then
    echo -e "${YELLOW}⚠️  Database not found, creating with seed data...${NC}"
    python3 seed_data.py
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ Failed to initialize database${NC}"
        exit 1
    fi
    echo -e "${GREEN}✅ Database initialized with sample data${NC}"
else
    echo -e "${GREEN}✅ Database already exists${NC}"
fi

# Create logs directory
mkdir -p logs

echo -e "${GREEN}🚀 Starting services...${NC}"
echo ""

# Start Flask backend
echo -e "${BLUE}🔧 Starting Flask backend server...${NC}"
python3 web_monitor.py &
FLASK_PID=$!

# Wait a moment for Flask to start
sleep 3

if ! ps -p $FLASK_PID > /dev/null 2>&1; then
    echo -e "${RED}❌ Failed to start Flask backend${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Flask backend started (PID: $FLASK_PID)${NC}"

# Start React frontend
echo -e "${BLUE}🎨 Starting React frontend...${NC}"
cd ui
npm run dev -- --host 0.0.0.0 &
REACT_PID=$!
cd ..

echo -e "${GREEN}✅ React frontend started (PID: $REACT_PID)${NC}"

# Wait forever until interrupted
wait

