#!/bin/bash

# SwiftHire Testing Script
echo "🧪 Running SwiftHire Tests..."

# Backend Tests
echo "🔍 Testing Backend..."
cd backend
python backend_test_comprehensive.py

if [ $? -eq 0 ]; then
    echo "✅ Backend tests passed"
else
    echo "❌ Backend tests failed"
    exit 1
fi

# Frontend Tests
echo "🔍 Testing Frontend..."
cd ../frontend
yarn test --watchAll=false

if [ $? -eq 0 ]; then
    echo "✅ Frontend tests passed"
else
    echo "❌ Frontend tests failed"
    exit 1
fi

# Integration Tests
echo "🔗 Running Integration Tests..."
# Add integration test commands here

echo "🎉 All tests passed!"