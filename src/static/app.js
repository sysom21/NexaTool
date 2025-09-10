// NexaTool Frontend JavaScript
class NexaTool {
    constructor() {
        this.currentUser = null;
        this.sessionToken = localStorage.getItem('session_token');
        this.currentTool = null;
        this.selectedFiles = [];
        this.isArabic = true;
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.checkAuthStatus();
        this.renderTools();
    }

    setupEventListeners() {
        // Navigation
        document.getElementById('getStartedBtn').addEventListener('click', () => {
            if (this.currentUser) {
                this.showDashboard();
            } else {
                this.showModal('loginModal');
            }
        });

        // Auth buttons
        document.getElementById('loginBtn').addEventListener('click', () => this.showModal('loginModal'));
        document.getElementById('registerBtn').addEventListener('click', () => this.showModal('registerModal'));
        document.getElementById('logoutBtn').addEventListener('click', () => this.logout());

        // Modal controls
        document.getElementById('closeLoginModal').addEventListener('click', () => this.hideModal('loginModal'));
        document.getElementById('closeRegisterModal').addEventListener('click', () => this.hideModal('registerModal'));
        document.getElementById('closeUpgradeModal').addEventListener('click', () => this.hideModal('upgradeModal'));

        // Modal switching
        document.getElementById('showRegisterModal').addEventListener('click', () => {
            this.hideModal('loginModal');
            this.showModal('registerModal');
        });
        document.getElementById('showLoginModal').addEventListener('click', () => {
            this.hideModal('registerModal');
            this.showModal('loginModal');
        });

        // Forms
        document.getElementById('loginForm').addEventListener('submit', (e) => this.handleLogin(e));
        document.getElementById('registerForm').addEventListener('submit', (e) => this.handleRegister(e));

        // OAuth buttons
        document.getElementById('googleLoginBtn').addEventListener('click', () => this.handleGoogleLogin());
        document.getElementById('appleLoginBtn').addEventListener('click', () => this.handleAppleLogin());

        // Upgrade
        document.getElementById('upgradeBtn').addEventListener('click', () => this.showModal('upgradeModal'));

        // File upload
        document.getElementById('selectFilesBtn').addEventListener('click', () => {
            document.getElementById('fileInput').click();
        });
        document.getElementById('fileInput').addEventListener('change', (e) => this.handleFileSelect(e));

        // Process button
        document.getElementById('processBtn').addEventListener('click', () => this.processFiles());

        // Language toggle
        document.getElementById('langToggle').addEventListener('click', () => this.toggleLanguage());

        // Drag and drop
        const fileUpload = document.getElementById('fileUpload');
        fileUpload.addEventListener('dragover', (e) => {
            e.preventDefault();
            fileUpload.classList.add('border-blue-500', 'bg-blue-50');
        });
        fileUpload.addEventListener('dragleave', () => {
            fileUpload.classList.remove('border-blue-500', 'bg-blue-50');
        });
        fileUpload.addEventListener('drop', (e) => {
            e.preventDefault();
            fileUpload.classList.remove('border-blue-500', 'bg-blue-50');
            this.handleFileDrop(e);
        });
    }

    async checkAuthStatus() {
        if (!this.sessionToken) return;

        try {
            const response = await axios.get('/api/auth/me', {
                headers: { Authorization: `Bearer ${this.sessionToken}` }
            });

            if (response.data.success) {
                this.currentUser = response.data.user;
                this.updateUI();
            } else {
                this.logout();
            }
        } catch (error) {
            console.error('Auth check failed:', error);
            this.logout();
        }
    }

    async handleLogin(e) {
        e.preventDefault();
        
        const email = document.getElementById('loginEmail').value;
        const password = document.getElementById('loginPassword').value;

        try {
            const response = await axios.post('/api/auth/login', {
                email,
                password
            });

            if (response.data.success) {
                this.sessionToken = response.data.session_token;
                localStorage.setItem('session_token', this.sessionToken);
                this.currentUser = response.data.user;
                this.hideModal('loginModal');
                this.updateUI();
                this.showNotification('تم تسجيل الدخول بنجاح!', 'success');
            }
        } catch (error) {
            const message = error.response?.data?.error || 'حدث خطأ في تسجيل الدخول';
            this.showNotification(message, 'error');
        }
    }

    async handleRegister(e) {
        e.preventDefault();
        
        const name = document.getElementById('registerName').value;
        const email = document.getElementById('registerEmail').value;
        const password = document.getElementById('registerPassword').value;

        try {
            const response = await axios.post('/api/auth/register', {
                name,
                email,
                password
            });

            if (response.data.success) {
                this.sessionToken = response.data.session_token;
                localStorage.setItem('session_token', this.sessionToken);
                this.currentUser = response.data.user;
                this.hideModal('registerModal');
                this.updateUI();
                this.showNotification('تم إنشاء الحساب بنجاح!', 'success');
            }
        } catch (error) {
            const message = error.response?.data?.error || 'حدث خطأ في إنشاء الحساب';
            this.showNotification(message, 'error');
        }
    }

    async handleGoogleLogin() {
        // Simulate Google OAuth (in real app, use Google SDK)
        const mockGoogleData = {
            google_id: 'google_' + Date.now(),
            email: 'user@gmail.com',
            name: 'مستخدم Google'
        };

        try {
            const response = await axios.post('/api/auth/google-auth', mockGoogleData);
            
            if (response.data.success) {
                this.sessionToken = response.data.session_token;
                localStorage.setItem('session_token', this.sessionToken);
                this.currentUser = response.data.user;
                this.hideModal('loginModal');
                this.updateUI();
                this.showNotification('تم تسجيل الدخول بـ Google بنجاح!', 'success');
            }
        } catch (error) {
            const message = error.response?.data?.error || 'حدث خطأ في تسجيل الدخول بـ Google';
            this.showNotification(message, 'error');
        }
    }

    async handleAppleLogin() {
        // Simulate Apple OAuth (in real app, use Apple SDK)
        const mockAppleData = {
            apple_id: 'apple_' + Date.now(),
            email: 'user@icloud.com',
            name: 'مستخدم Apple'
        };

        try {
            const response = await axios.post('/api/auth/apple-auth', mockAppleData);
            
            if (response.data.success) {
                this.sessionToken = response.data.session_token;
                localStorage.setItem('session_token', this.sessionToken);
                this.currentUser = response.data.user;
                this.hideModal('loginModal');
                this.updateUI();
                this.showNotification('تم تسجيل الدخول بـ Apple بنجاح!', 'success');
            }
        } catch (error) {
            const message = error.response?.data?.error || 'حدث خطأ في تسجيل الدخول بـ Apple';
            this.showNotification(message, 'error');
        }
    }

    logout() {
        this.currentUser = null;
        this.sessionToken = null;
        localStorage.removeItem('session_token');
        this.updateUI();
        this.showLandingPage();
        this.showNotification('تم تسجيل الخروج بنجاح!', 'info');
    }

    updateUI() {
        const authButtons = document.getElementById('authButtons');
        const userMenu = document.getElementById('userMenu');
        const userName = document.getElementById('userName');

        if (this.currentUser) {
            authButtons.classList.add('hidden');
            userMenu.classList.remove('hidden');
            userName.textContent = this.currentUser.name;
        } else {
            authButtons.classList.remove('hidden');
            userMenu.classList.add('hidden');
        }
    }

    renderTools() {
        const tools = [
            { id: 'merge', name: 'دمج PDF', description: 'دمج عدة ملفات PDF في ملف واحد', icon: 'fas fa-layer-group', color: 'blue' },
            { id: 'split', name: 'تقسيم PDF', description: 'تقسيم ملف PDF إلى صفحات منفصلة', icon: 'fas fa-cut', color: 'green' },
            { id: 'compress', name: 'ضغط PDF', description: 'تقليل حجم ملف PDF', icon: 'fas fa-compress-alt', color: 'purple' },
            { id: 'rotate', name: 'تدوير PDF', description: 'تدوير صفحات PDF', icon: 'fas fa-redo', color: 'orange' },
            { id: 'protect', name: 'حماية PDF', description: 'إضافة كلمة مرور لحماية PDF', icon: 'fas fa-lock', color: 'red' },
            { id: 'unlock', name: 'إلغاء حماية PDF', description: 'إزالة كلمة المرور من PDF', icon: 'fas fa-unlock', color: 'yellow' }
        ];

        const toolsGrid = document.getElementById('toolsGrid');
        const dashboardTools = document.getElementById('dashboardTools');

        const toolsHTML = tools.map(tool => `
            <div class="bg-white rounded-lg shadow-md p-6 card-hover cursor-pointer" onclick="nexaTool.selectTool('${tool.id}')">
                <div class="text-center">
                    <div class="w-16 h-16 bg-${tool.color}-100 rounded-full flex items-center justify-center mx-auto mb-4">
                        <i class="${tool.icon} text-2xl text-${tool.color}-600"></i>
                    </div>
                    <h3 class="text-xl font-semibold mb-2">${tool.name}</h3>
                    <p class="text-gray-600 text-sm">${tool.description}</p>
                </div>
            </div>
        `).join('');

        if (toolsGrid) toolsGrid.innerHTML = toolsHTML;
        if (dashboardTools) dashboardTools.innerHTML = toolsHTML;
    }

    selectTool(toolId) {
        if (!this.currentUser) {
            this.showModal('loginModal');
            return;
        }

        this.currentTool = toolId;
        this.showToolPage(toolId);
    }

    showToolPage(toolId) {
        const tools = {
            merge: { name: 'دمج PDF', description: 'اختر عدة ملفات PDF لدمجها في ملف واحد' },
            split: { name: 'تقسيم PDF', description: 'اختر ملف PDF لتقسيمه إلى صفحات منفصلة' },
            compress: { name: 'ضغط PDF', description: 'اختر ملف PDF لتقليل حجمه' },
            rotate: { name: 'تدوير PDF', description: 'اختر ملف PDF لتدوير صفحاته' },
            protect: { name: 'حماية PDF', description: 'اختر ملف PDF لإضافة كلمة مرور' },
            unlock: { name: 'إلغاء حماية PDF', description: 'اختر ملف PDF محمي لإزالة كلمة المرور' }
        };

        const tool = tools[toolId];
        document.getElementById('toolTitle').textContent = tool.name;
        document.getElementById('toolDescription').textContent = tool.description;

        // Reset file input
        document.getElementById('fileInput').multiple = toolId === 'merge';
        this.selectedFiles = [];
        this.updateFilesList();

        this.showPage('toolPage');
    }

    handleFileSelect(e) {
        const files = Array.from(e.target.files);
        this.selectedFiles = files;
        this.updateFilesList();
    }

    handleFileDrop(e) {
        const files = Array.from(e.dataTransfer.files).filter(file => file.type === 'application/pdf');
        this.selectedFiles = files;
        this.updateFilesList();
    }

    updateFilesList() {
        const selectedFilesDiv = document.getElementById('selectedFiles');
        const filesList = document.getElementById('filesList');
        const processBtn = document.getElementById('processBtn');

        if (this.selectedFiles.length > 0) {
            selectedFilesDiv.classList.remove('hidden');
            filesList.innerHTML = this.selectedFiles.map(file => `
                <div class="flex items-center justify-between bg-gray-50 p-3 rounded">
                    <div class="flex items-center">
                        <i class="fas fa-file-pdf text-red-500 ml-2"></i>
                        <span>${file.name}</span>
                        <span class="text-sm text-gray-500 mr-2">(${(file.size / 1024 / 1024).toFixed(2)} MB)</span>
                    </div>
                </div>
            `).join('');
            processBtn.disabled = false;
        } else {
            selectedFilesDiv.classList.add('hidden');
            processBtn.disabled = true;
        }
    }

    async processFiles() {
        if (this.selectedFiles.length === 0) return;

        const processBtn = document.getElementById('processBtn');
        const processIcon = document.getElementById('processIcon');
        const processText = document.getElementById('processText');
        const progressSection = document.getElementById('progressSection');
        const progressBar = document.getElementById('progressBar');
        const progressText = document.getElementById('progressText');
        const resultSection = document.getElementById('resultSection');

        // Show progress
        processBtn.disabled = true;
        processIcon.className = 'fas fa-spinner loading ml-2';
        processText.textContent = 'جاري المعالجة...';
        progressSection.classList.remove('hidden');
        resultSection.classList.add('hidden');

        // Simulate progress
        let progress = 0;
        const progressInterval = setInterval(() => {
            progress += Math.random() * 20;
            if (progress > 90) progress = 90;
            progressBar.style.width = progress + '%';
        }, 200);

        try {
            const formData = new FormData();
            
            if (this.currentTool === 'merge') {
                this.selectedFiles.forEach(file => {
                    formData.append('files', file);
                });
            } else {
                formData.append('file', this.selectedFiles[0]);
            }

            const response = await axios.post(`/api/pdf/${this.currentTool}`, formData, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                    'Authorization': `Bearer ${this.sessionToken}`
                }
            });

            clearInterval(progressInterval);
            progressBar.style.width = '100%';
            progressText.textContent = 'اكتملت المعالجة!';

            setTimeout(() => {
                progressSection.classList.add('hidden');
                resultSection.classList.remove('hidden');
                
                const resultMessage = document.getElementById('resultMessage');
                const downloadBtn = document.getElementById('downloadBtn');
                
                resultMessage.textContent = response.data.message;
                downloadBtn.onclick = () => this.downloadResult(response.data.task_id);

                // Reset button
                processBtn.disabled = false;
                processIcon.className = 'fas fa-play ml-2';
                processText.textContent = 'معالجة الملفات';
            }, 1000);

        } catch (error) {
            clearInterval(progressInterval);
            progressSection.classList.add('hidden');
            
            const message = error.response?.data?.error || 'حدث خطأ أثناء معالجة الملفات';
            this.showNotification(message, 'error');

            // Reset button
            processBtn.disabled = false;
            processIcon.className = 'fas fa-play ml-2';
            processText.textContent = 'معالجة الملفات';

            if (error.response?.data?.upgrade_required) {
                this.showModal('upgradeModal');
            }
        }
    }

    async downloadResult(taskId) {
        try {
            const response = await axios.get(`/api/pdf/download/${taskId}`, {
                headers: { Authorization: `Bearer ${this.sessionToken}` },
                responseType: 'blob'
            });

            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `${this.currentTool}_result.${this.currentTool === 'split' ? 'zip' : 'pdf'}`);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);

        } catch (error) {
            this.showNotification('حدث خطأ أثناء تحميل الملف', 'error');
        }
    }

    showModal(modalId) {
        document.getElementById(modalId).classList.remove('hidden');
    }

    hideModal(modalId) {
        document.getElementById(modalId).classList.add('hidden');
    }

    showPage(pageId) {
        const pages = ['landingPage', 'dashboard', 'toolPage'];
        pages.forEach(page => {
            document.getElementById(page).classList.add('hidden');
        });
        document.getElementById(pageId).classList.remove('hidden');
    }

    showLandingPage() {
        this.showPage('landingPage');
    }

    showDashboard() {
        this.showPage('dashboard');
        this.updateDashboard();
    }

    async updateDashboard() {
        if (!this.currentUser) return;

        document.getElementById('dashboardUserName').textContent = this.currentUser.name;
        document.getElementById('subscriptionType').textContent = this.currentUser.subscription_type === 'premium' ? 'مدفوع' : 'مجاني';
        document.getElementById('tasksUsed').textContent = this.currentUser.daily_tasks_used || 0;
    }

    toggleLanguage() {
        this.isArabic = !this.isArabic;
        const langToggle = document.getElementById('langToggle');
        const html = document.documentElement;

        if (this.isArabic) {
            html.setAttribute('lang', 'ar');
            html.setAttribute('dir', 'rtl');
            langToggle.textContent = 'English';
        } else {
            html.setAttribute('lang', 'en');
            html.setAttribute('dir', 'ltr');
            langToggle.textContent = 'العربية';
        }
    }

    showNotification(message, type = 'info') {
        const colors = {
            success: 'bg-green-500',
            error: 'bg-red-500',
            info: 'bg-blue-500',
            warning: 'bg-yellow-500'
        };

        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 ${colors[type]} text-white px-6 py-3 rounded-lg shadow-lg z-50 transform translate-x-full transition-transform duration-300`;
        notification.textContent = message;

        document.body.appendChild(notification);

        setTimeout(() => {
            notification.classList.remove('translate-x-full');
        }, 100);

        setTimeout(() => {
            notification.classList.add('translate-x-full');
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
    }
}

// Initialize the app
const nexaTool = new NexaTool();

