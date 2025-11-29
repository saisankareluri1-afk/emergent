#!/bin/bash

# SwiftHire Deployment Script
echo "🚀 Deploying SwiftHire..."

# Build production images
echo "🏗️ Building production images..."
docker-compose -f docker-compose.prod.yml build

# Run pre-deployment tests
echo "🧪 Running pre-deployment tests..."
./test.sh

if [ $? -ne 0 ]; then
    echo "❌ Pre-deployment tests failed. Aborting deployment."
    exit 1
fi

# Deploy to production
echo "📦 Deploying to production..."
docker-compose -f docker-compose.prod.yml up -d

# Health check
echo "🔍 Performing health checks..."
sleep 30

if curl -f $BACKEND_URL/api/health > /dev/null 2>&1; then
    echo "✅ Production deployment successful"
else
    echo "❌ Production health check failed"
    exit 1
fi

echo "🎉 SwiftHire deployed successfully!"