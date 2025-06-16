#!/bin/bash
# Setup configuration files for DevOps container

set -e

# Get username from environment (passed via build arg)
USERNAME=${USERNAME:-devuser}
USER_HOME="/home/$USERNAME"
CONFIG_DIR="$USER_HOME/.config"

echo "🔧 Setting up DevOps container configurations..."

# Create config directories
mkdir -p "$CONFIG_DIR/git"
mkdir -p "$CONFIG_DIR/nvim"
mkdir -p "$USER_HOME/.local/bin"

# Set up Bash configuration (aliases already added in Dockerfile)
echo "✅ Using bash with basic aliases configured in Dockerfile"

# Set up tmux configuration
if [ ! -f "$USER_HOME/.tmux.conf" ]; then
    cat > "$USER_HOME/.tmux.conf" << 'EOF'
# DevOps Container Tmux Configuration

# Set prefix to Ctrl-a
unbind C-b
set-option -g prefix C-a
bind-key C-a send-prefix

# Split panes using | and -
bind | split-window -h
bind - split-window -v
unbind '"'
unbind %

# Reload config file
bind r source-file ~/.tmux.conf \; display-message "Config reloaded!"

# Switch panes using Alt-arrow without prefix
bind -n M-Left select-pane -L
bind -n M-Right select-pane -R
bind -n M-Up select-pane -U
bind -n M-Down select-pane -D

# Enable mouse mode
set -g mouse on

# Start windows and panes at 1, not 0
set -g base-index 1
setw -g pane-base-index 1

# Status bar
set -g status-bg blue
set -g status-fg white
set -g status-left '[#S] '
set -g status-right '%Y-%m-%d %H:%M'

# Terminal colors
set -g default-terminal "screen-256color"

# History limit
set -g history-limit 10000
EOF
fi

# Starship not used - keeping bash simple

# Basic Neovim configuration
if [ ! -f "$CONFIG_DIR/nvim/init.vim" ]; then
    mkdir -p "$CONFIG_DIR/nvim"
    cat > "$CONFIG_DIR/nvim/init.vim" << 'EOF'
" DevOps Container Neovim Configuration

" Basic settings
set number
set relativenumber
set tabstop=4
set shiftwidth=4
set expandtab
set autoindent
set smartindent
set mouse=a
set clipboard=unnamedplus
set ignorecase
set smartcase
set incsearch
set hlsearch
set wrap
set linebreak
set cursorline

" Color scheme
syntax enable
set background=dark
colorscheme desert

" Key mappings
let mapleader = " "

" File navigation
nnoremap <leader>e :Ex<CR>

" Buffer navigation
nnoremap <leader>bn :bnext<CR>
nnoremap <leader>bp :bprevious<CR>
nnoremap <leader>bd :bdelete<CR>

" Search
nnoremap <leader>/ :nohlsearch<CR>

" Split navigation
nnoremap <C-h> <C-w>h
nnoremap <C-j> <C-w>j
nnoremap <C-k> <C-w>k
nnoremap <C-l> <C-w>l

" Quick save
nnoremap <leader>w :w<CR>

" Terminal
nnoremap <leader>t :terminal<CR>

" Auto-commands
autocmd FileType yaml setlocal ts=2 sts=2 sw=2 expandtab
autocmd FileType json setlocal ts=2 sts=2 sw=2 expandtab
autocmd FileType terraform setlocal ts=2 sts=2 sw=2 expandtab
EOF
fi

# Set proper ownership (use numeric GID since group name might not match username)
USER_UID=$(id -u $USERNAME)
USER_GID=$(id -g $USERNAME)
chown -R $USER_UID:$USER_GID "$USER_HOME"

echo "✅ Configuration setup complete!"