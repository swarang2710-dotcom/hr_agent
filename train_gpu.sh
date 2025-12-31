#!/bin/bash

# =============================================================================
# Train Question Recommender on GPU
# =============================================================================
# This script trains the T5 question recommender on GPU (CUDA or MPS)
# Checkpoint: checkpoints/question_recommender/
# =============================================================================

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo ""
echo -e "${BLUE}=============================================${NC}"
echo -e "${BLUE}   T5 Question Recommender Training${NC}"
echo -e "${BLUE}=============================================${NC}"
echo ""

cd "$(dirname "$0")"

# Activate virtual environment
if [ -d "backend/venv" ]; then
    source backend/venv/bin/activate
    echo -e "${GREEN}✓ Virtual environment activated${NC}"
else
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    cd backend
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cd ..
fi

# Check GPU availability
echo ""
echo -e "${YELLOW}Checking GPU availability...${NC}"
python3 -c "
import torch
if torch.cuda.is_available():
    print(f'🚀 CUDA GPU Available: {torch.cuda.get_device_name(0)}')
    print(f'   Memory: {torch.cuda.get_device_properties(0).total_memory / (1024**3):.1f} GB')
elif torch.backends.mps.is_available():
    print('🍎 Apple Silicon MPS Available')
else:
    print('💻 No GPU detected - will use CPU')
"

echo ""
echo -e "${BLUE}Starting training...${NC}"
echo ""

# Run training script
cd backend
python training/train_question_recommender.py \
    --model_name "google/flan-t5-small" \
    --output_dir "checkpoints/question_recommender" \
    --train_file "data/question_training.jsonl" \
    --num_epochs 5 \
    --batch_size 8 \
    --learning_rate 3e-5

echo ""
echo -e "${GREEN}=============================================${NC}"
echo -e "${GREEN}   Training Complete!${NC}"
echo -e "${GREEN}=============================================${NC}"
echo ""
echo "Model saved to: backend/checkpoints/question_recommender/"
echo ""
