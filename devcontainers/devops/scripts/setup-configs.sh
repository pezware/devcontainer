#!/bin/bash
# Setup configuration files for DevOps container

set -e

USER_HOME="/home/devuser"
CONFIG_DIR="$USER_HOME/.config"

echo "🔧 Setting up DevOps container configurations..."

# Create config directories
mkdir -p "$CONFIG_DIR/git"
mkdir -p "$CONFIG_DIR/nvim"
mkdir -p "$USER_HOME/.local/bin"

# Set up Zsh configuration
if [ ! -f "$USER_HOME/.zshrc" ]; then
    cat > "$USER_HOME/.zshrc" << 'EOF'
# DevOps Container Zsh Configuration

# Oh My Zsh configuration
export ZSH="$HOME/.oh-my-zsh"
ZSH_THEME="robbyrussell"

# Plugins
plugins=(
    git
    docker
    kubectl
    terraform
    aws
    gh
    python
    zsh-autosuggestions
    zsh-syntax-highlighting
)

source $ZSH/oh-my-zsh.sh

# Starship prompt
eval "$(starship init zsh)"

# Environment variables
export PATH="$HOME/.local/bin:$PATH"
export EDITOR="nvim"
export TERM="xterm-256color"

# UV Python package manager
export UV_SYSTEM_PYTHON=1
export UV_VENV_DIR="$HOME/.venvs"

# Activate default Python venv if it exists
if [ -d "$HOME/.venvs/default" ]; then
    source "$HOME/.venvs/default/bin/activate"
fi

# Aliases
alias ll="exa -la"
alias ls="exa"
alias cat="bat"
alias find="fd"
alias grep="rg"
alias k="kubectl"
alias tf="terraform"
alias tg="terragrunt"
alias dc="docker-compose"
alias activate="source $HOME/.venvs/default/bin/activate"

# Docker aliases
alias dps="docker ps"
alias di="docker images"
alias drun="docker run -it --rm"
alias dexec="docker exec -it"

# Kubernetes aliases
alias kgp="kubectl get pods"
alias kgs="kubectl get services"
alias kgd="kubectl get deployments"
alias kdp="kubectl describe pod"
alias kl="kubectl logs"

# AWS aliases
alias awsp="aws sts get-caller-identity"
alias awsl="aws s3 ls"

# Git aliases
alias gs="git status"
alias ga="git add"
alias gc="git commit"
alias gp="git push"
alias gl="git pull"
alias gd="git diff"

# Functions
# Quick AWS profile switching
awsprofile() {
    export AWS_PROFILE=$1
    echo "AWS profile set to: $AWS_PROFILE"
}

# Quick Kubernetes context switching
kctx() {
    kubectl config use-context $1
}

# Quick Docker container shell
dsh() {
    docker exec -it $1 /bin/bash || docker exec -it $1 /bin/sh
}

# Terraform workspace switching
tfws() {
    terraform workspace select $1
}

echo "🚀 DevOps container ready!"
echo "Available tools: docker, kubectl, terraform, aws, gh, nvim"
EOF
fi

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

# Set up Starship prompt configuration
if [ ! -f "$CONFIG_DIR/starship.toml" ]; then
    cat > "$CONFIG_DIR/starship.toml" << 'EOF'
# DevOps Container Starship Configuration

format = """
$username\
$hostname\
$directory\
$git_branch\
$git_state\
$git_status\
$docker_context\
$kubernetes\
$terraform\
$aws\
$python\
$cmd_duration\
$line_break\
$character"""

[username]
style_user = "white bold"
style_root = "black bold"
format = "[$user]($style) "
disabled = false
show_always = true

[hostname]
ssh_only = false
format = "on [$hostname](bold red) "
disabled = false

[directory]
style = "blue bold"
read_only = " 🔒"
truncation_length = 4
truncate_to_repo = false

[character]
success_symbol = "[➜](bold green)"
error_symbol = "[➜](bold red)"

[git_branch]
symbol = "🌱 "
truncation_length = 20
style = "bold purple"

[git_status]
style = "red bold"

[docker_context]
symbol = "🐳 "
style = "blue bold"

[kubernetes]
symbol = "☸️ "
style = "cyan bold"
disabled = false

[terraform]
symbol = "💠 "
style = "purple bold"

[aws]
symbol = "☁️ "
style = "yellow bold"

[python]
symbol = "🐍 "
style = "green bold"

[cmd_duration]
style = "yellow"
EOF
fi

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

# Set proper ownership
chown -R devuser:devuser "$USER_HOME"

echo "✅ Configuration setup complete!"