#!/bin/bash

# AMKIP Setup Script
# Automates the setup process for the AMKIP platform

set -e

echo "🚀 AMKIP Setup Script"
echo "====================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

# Check prerequisites
echo "📋 Checking prerequisites..."

# Check Docker
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi
print_success "Docker is installed"

# Check Docker Compose
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi
print_success "Docker Compose is installed"

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    print_info "Creating .env file from .env.example..."
    cp .env.example .env
    print_success ".env file created"
else
    print_info ".env file already exists, skipping..."
fi

# Create necessary directories
print_info "Creating required directories..."
mkdir -p backend/logs
mkdir -p backend/uploads
mkdir -p frontend/dist
print_success "Directories created"

# Build and start services
print_info "Building Docker images (this may take a few minutes)..."
docker-compose build

print_success "Docker images built successfully"

print_info "Starting services..."
docker-compose up -d

print_success "Services started"

# Wait for services to be healthy
print_info "Waiting for services to be ready..."
sleep 10

# Check service health
print_info "Checking service health..."

# Check PostgreSQL
if docker-compose exec -T postgres pg_isready -U amkip_user &> /dev/null; then
    print_success "PostgreSQL is ready"
else
    print_error "PostgreSQL is not responding"
fi

# Check if Ollama container is running
if docker ps | grep -q amkip-ollama; then
    print_success "Ollama is running"
    
    # Pull Mistral model
    print_info "Pulling Mistral model for Ollama (this may take a few minutes)..."
    docker exec amkip-ollama ollama pull mistral
    print_success "Mistral model pulled successfully"
else
    print_error "Ollama container is not running"
fi

# Print access information
echo ""
echo "============================================"
print_success "AMKIP Setup Complete!"
echo "============================================"
echo ""
echo "🌐 Access URLs:"
echo "  Frontend:        http://localhost:3000"
echo "  Backend API:     http://localhost:8000"
echo "  API Docs:        http://localhost:8000/docs"
echo "  Neo4j Browser:   http://localhost:7474"
echo "  Qdrant Dashboard: http://localhost:6333/dashboard"
echo "  n8n Workflows:   http://localhost:5678"
echo ""
echo "📚 Getting Started:"
echo "  1. Open http://localhost:3000 in your browser"
echo "  2. Go to the Upload page"
echo "  3. Add a GitHub repository or upload a file"
echo "  4. Start asking questions in the Chat page"
echo ""
echo "🛠️  Useful Commands:"
echo "  View logs:       docker-compose logs -f"
echo "  Stop services:   docker-compose stop"
echo "  Restart:         docker-compose restart"
echo "  Clean up:        docker-compose down -v"
echo ""
echo "📖 Full documentation: See README.md"
echo ""
