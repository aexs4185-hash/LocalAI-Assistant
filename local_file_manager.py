#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地资料管理助手 - 基于天行API机器人
功能：通过AI机器人快速查找和管理本地文件资料
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import requests
import json
import os
import sqlite3
import time
from datetime import datetime
import threading
import urllib.parse
from offline_engine import OfflineEngine

class LocalFileManager:
    def __init__(self, root):
        self.root = root
        self.root.title("本地资料管理助手")
        # 初始大小，实际大小由center_main_window设置
        self.root.geometry("1000x800")
        
        # 居中显示主窗口
        self.center_main_window()
        
        # API配置（默认值，稍后从数据库加载）
        self.api_key = "85989bb240f7fe181c50c46224674c6f"
        self.api_url = "https://apis.tianapi.com/robot/index"
        
        # 初始化数据库
        self.init_database()
        
        # 从数据库加载 API KEY
        saved_key = self.load_user_setting('api_key', self.api_key)
        if saved_key:
            self.api_key = saved_key
        
        # 初始化离线引擎
        self.offline_engine = OfflineEngine(self.conn)
        
        # 存储隐藏的搜索结果
        self.hidden_results = {}
        
        # 工具提示相关 - 使用单一的 Toplevel，避免重复创建
        self.tooltip = None
        self.tooltip_window = None
        
        # 记录已绑定的 tooltip tag，避免重复绑定
        self.bound_tooltip_tags = set()
        
        # 历史记录相关
        self.input_history = []
        self.history_index = -1
        self.current_input = ""
        
        # 文件列表加载状态
        self.files_loaded = False
        self.loading_progress = 0
        self.total_files = 0
        
        # 文件夹过滤变量
        self.folder_filter_vars = {}
        self.selected_folders = []
        
        # 文件类型过滤变量
        self.selected_file_types = []
        
        # 创建界面
        self.create_widgets()
        
        # 不在启动时加载文件列表
        # self.load_indexed_files()  # 延迟加载
        
        # 加载用户设置
        self.load_user_settings()
        
        # 加载输入历史记录
        self.load_input_history()
        
        # 焦点管理：默认开启自动聚焦
        self.auto_focus_enabled = True
        
        # 绑定窗口激活事件，根据状态决定是否聚焦输入框
        self.root.bind('<FocusIn>', lambda e: self.handle_focus_in(e))
        
        # 启动后设置焦点到输入框
        self.root.after(100, self.set_input_focus)
        
        # UI稳定后延迟加载文件列表（3秒后）
        self.root.after(3000, self.start_background_loading)
    
    def handle_focus_in(self, event):
        """处理焦点进入事件"""
        # 只有在自动聚焦开启时才将焦点设置到输入框
        if self.auto_focus_enabled:
            # 延迟一点执行，避免与其他焦点事件冲突
            self.root.after(10, self.set_input_focus)
    
    def set_input_focus(self):
        """设置焦点到输入框"""
        try:
            if hasattr(self, 'question_entry') and self.auto_focus_enabled:
                self.question_entry.focus_set()
        except:
            pass
    
    def disable_auto_focus(self, event=None):
        """禁用自动聚焦（双击聊天记录区域时）"""
        self.auto_focus_enabled = False
        # 将焦点设置到聊天显示区域，允许选择文本
        self.chat_display.focus_set()
        return None  # 不阻止默认行为
    
    def enable_auto_focus(self, event=None):
        """启用自动聚焦（点击输入框时）"""
        self.auto_focus_enabled = True
        return None  # 不阻止默认行为
    
    def open_api_config(self):
        """打开 API KEY 配置对话框"""
        config_window = tk.Toplevel(self.root)
        config_window.title("API KEY 配置")
        config_window.geometry("500x300")
        config_window.transient(self.root)
        config_window.grab_set()
        
        # 居中显示
        config_window.update_idletasks()
        x = (config_window.winfo_screenwidth() - 500) // 2
        y = (config_window.winfo_screenheight() - 300) // 2
        config_window.geometry(f"500x300+{x}+{y}")
        
        main_frame = ttk.Frame(config_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 说明文字
        ttk.Label(main_frame, text="天行 API KEY 配置", 
                 font=('Arial', 12, 'bold')).pack(pady=(0, 10))
        
        ttk.Label(main_frame, text="请输入您的天行 API KEY（用于在线模式）：",
                 wraplength=450).pack(pady=(0, 10))
        
        # API KEY 输入框
        key_frame = ttk.Frame(main_frame)
        key_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(key_frame, text="API KEY:").pack(side=tk.LEFT, padx=(0, 10))
        
        key_entry = ttk.Entry(key_frame, width=40)
        key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 加载当前保存的 API KEY
        saved_key = self.load_user_setting('api_key', self.api_key)
        key_entry.insert(0, saved_key)
        
        # 提示信息
        ttk.Label(main_frame, text="提示：如果没有 API KEY，请访问 https://www.tianapi.com/ 注册获取",
                 foreground="gray", wraplength=450).pack(pady=(0, 10))
        
        # 按钮区域
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X)
        
        def save_api_key():
            """保存 API KEY"""
            new_key = key_entry.get().strip()
            if new_key:
                self.api_key = new_key
                self.save_user_setting('api_key', new_key)
                messagebox.showinfo("成功", "API KEY 已保存！")
                config_window.destroy()
            else:
                messagebox.showwarning("警告", "API KEY 不能为空！")
        
        def reset_to_default():
            """恢复默认 KEY"""
            default_key = "85989bb240f7fe181c50c46224674c6f"
            key_entry.delete(0, tk.END)
            key_entry.insert(0, default_key)
        
        ttk.Button(btn_frame, text="保存", command=save_api_key).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="恢复默认", command=reset_to_default).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="取消", command=config_window.destroy).pack(side=tk.RIGHT)
    
    def apply_theme(self):
        """应用主题"""
        theme = self.theme_var.get()
        
        # 保存主题设置
        self.save_user_setting('theme', theme)
        
        # 创建样式对象
        style = ttk.Style()
        
        if theme == "dark":
            # 暗黑主题配色
            bg_color = "#2b2b2b"
            fg_color = "#e0e0e0"
            chat_bg = "#1e1e1e"
            chat_fg = "#e0e0e0"
            entry_bg = "#3c3c3c"
            entry_fg = "#ffffff"
            select_bg = "#4a4a4a"
            select_fg = "#ffffff"
            button_bg = "#3c3c3c"
            button_fg = "#e0e0e0"
            
            # 尝试设置 Windows 暗黑标题栏（仅 Windows 10/11）
            try:
                import ctypes
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
                # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, 20, ctypes.byref(ctypes.c_int(1)), ctypes.sizeof(ctypes.c_int)
                )
            except:
                pass
            
            # 设置主窗口背景
            self.root.configure(bg=bg_color)
            
            # 配置 ttk 样式
            style.theme_use('clam')  # 使用 clam 主题作为基础
            
            # 配置各种控件样式
            style.configure(".", background=bg_color, foreground=fg_color, 
                          fieldbackground=entry_bg, selectbackground=select_bg)
            
            style.configure("TFrame", background=bg_color)
            style.configure("TLabel", background=bg_color, foreground=fg_color)
            style.configure("TLabelframe", background=bg_color, foreground=fg_color)
            style.configure("TLabelframe.Label", background=bg_color, foreground=fg_color)
            
            style.configure("TButton", background=button_bg, foreground=button_fg,
                          borderwidth=1, focuscolor=select_bg)
            style.map("TButton",
                     background=[('active', select_bg), ('pressed', '#555555')],
                     foreground=[('active', fg_color)])
            
            style.configure("TEntry", fieldbackground=entry_bg, foreground=entry_fg,
                          insertcolor=entry_fg, borderwidth=1)
            
            style.configure("TCombobox", fieldbackground=entry_bg, foreground=entry_fg,
                          background=button_bg, arrowcolor=fg_color, borderwidth=1)
            style.map("TCombobox",
                     fieldbackground=[('readonly', entry_bg)],
                     selectbackground=[('readonly', select_bg)],
                     selectforeground=[('readonly', fg_color)])
            
            style.configure("TCheckbutton", background=bg_color, foreground=fg_color)
            style.map("TCheckbutton",
                     background=[('active', bg_color)],
                     foreground=[('active', fg_color)])
            
            style.configure("TRadiobutton", background=bg_color, foreground=fg_color)
            style.map("TRadiobutton",
                     background=[('active', bg_color)],
                     foreground=[('active', fg_color)])
            
            style.configure("Treeview", background=entry_bg, foreground=fg_color,
                          fieldbackground=entry_bg, borderwidth=1)
            style.configure("Treeview.Heading", background=button_bg, foreground=fg_color,
                          borderwidth=1)
            style.map("Treeview",
                     background=[('selected', select_bg)],
                     foreground=[('selected', fg_color)])
            
            # 配置滚动条样式
            style.configure("Vertical.TScrollbar", 
                          background=button_bg, 
                          troughcolor=bg_color,
                          bordercolor=bg_color,
                          arrowcolor=fg_color,
                          darkcolor=button_bg,
                          lightcolor=button_bg)
            style.map("Vertical.TScrollbar",
                     background=[('active', select_bg), ('pressed', '#555555')])
            
            style.configure("Horizontal.TScrollbar",
                          background=button_bg,
                          troughcolor=bg_color,
                          bordercolor=bg_color,
                          arrowcolor=fg_color,
                          darkcolor=button_bg,
                          lightcolor=button_bg)
            style.map("Horizontal.TScrollbar",
                     background=[('active', select_bg), ('pressed', '#555555')])
            
            # 配置 Notebook 标签页样式（暗黑模式：黑底白字）
            style.configure("TNotebook", background=bg_color, borderwidth=0)
            style.configure("TNotebook.Tab", 
                          background="#1e1e1e",  # 未选中标签：黑色背景
                          foreground="#ffffff",   # 未选中标签：白色文字
                          padding=[10, 5],
                          borderwidth=1)
            style.map("TNotebook.Tab",
                     background=[('selected', '#2b2b2b')],  # 选中标签：深灰背景
                     foreground=[('selected', '#ffffff')],   # 选中标签：白色文字
                     expand=[('selected', [1, 1, 1, 0])])
            
            # 设置聊天显示区域
            self.chat_display.configure(bg=chat_bg, fg=chat_fg, insertbackground=chat_fg,
                                       selectbackground=select_bg, selectforeground=select_fg)
            
            # 更新超链接颜色
            self.chat_display.tag_configure("hyperlink", foreground="#6eb4ff", underline=True)
            self.chat_display.tag_configure("expand_button", foreground="#7fdb7f", underline=True)
            
            # 设置输入框（Entry 不是 ttk，需要单独设置）
            try:
                self.question_entry.configure(background=entry_bg, foreground=entry_fg,
                                            insertbackground=entry_fg,
                                            selectbackground=select_bg, selectforeground=select_fg)
            except:
                pass
            
        else:
            # 默认主题（浅色）
            bg_color = "SystemButtonFace"
            fg_color = "SystemButtonText"
            chat_bg = "#ffffff"
            chat_fg = "#000000"
            entry_bg = "#ffffff"
            entry_fg = "#000000"
            select_bg = "#0078d7"
            select_fg = "#ffffff"
            
            # 恢复 Windows 浅色标题栏
            try:
                import ctypes
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
                # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, 20, ctypes.byref(ctypes.c_int(0)), ctypes.sizeof(ctypes.c_int)
                )
            except:
                pass
            
            # 恢复默认主题
            try:
                style.theme_use('vista')  # Windows 默认主题
            except:
                try:
                    style.theme_use('winnative')
                except:
                    style.theme_use('default')
            
            # 设置主窗口背景
            self.root.configure(bg=bg_color)
            
            # 设置聊天显示区域
            self.chat_display.configure(bg=chat_bg, fg=chat_fg, insertbackground=chat_fg,
                                       selectbackground=select_bg, selectforeground=select_fg)
            
            # 恢复超链接颜色
            self.chat_display.tag_configure("hyperlink", foreground="blue", underline=True)
            self.chat_display.tag_configure("expand_button", foreground="green", underline=True)
            
            # 设置输入框
            try:
                self.question_entry.configure(background=entry_bg, foreground=entry_fg,
                                            insertbackground=entry_fg,
                                            selectbackground=select_bg, selectforeground=select_fg)
            except:
                pass
    
    def _apply_theme_to_window(self, window):
        """为指定窗口应用主题"""
        def apply_theme_delayed():
            theme = self.theme_var.get()
            
            if theme == "dark":
                # 暗黑主题配色
                bg_color = "#2b2b2b"
                
                # 尝试设置 Windows 暗黑标题栏（仅 Windows 10/11）
                try:
                    import ctypes
                    # 确保窗口已经完全创建
                    window.update_idletasks()
                    hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
                    if hwnd:
                        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                        ctypes.windll.dwmapi.DwmSetWindowAttribute(
                            hwnd, 20, ctypes.byref(ctypes.c_int(1)), ctypes.sizeof(ctypes.c_int)
                        )
                except Exception as e:
                    print(f"设置暗黑标题栏失败: {e}")
                
                # 设置窗口背景
                window.configure(bg=bg_color)
            else:
                # 浅色主题
                bg_color = "SystemButtonFace"
                
                # 恢复 Windows 浅色标题栏
                try:
                    import ctypes
                    # 确保窗口已经完全创建
                    window.update_idletasks()
                    hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
                    if hwnd:
                        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                        ctypes.windll.dwmapi.DwmSetWindowAttribute(
                            hwnd, 20, ctypes.byref(ctypes.c_int(0)), ctypes.sizeof(ctypes.c_int)
                        )
                except Exception as e:
                    print(f"恢复浅色标题栏失败: {e}")
                
                # 设置窗口背景
                window.configure(bg=bg_color)
        
        # 延迟执行以确保窗口完全初始化
        window.after(50, apply_theme_delayed)
    
    
    def center_main_window(self):
        """让主窗口在屏幕中央显示"""
        self.root.update_idletasks()
        
        # 获取窗口尺寸
        window_width = 1000
        
        # 获取屏幕尺寸
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # 高度设置为屏幕高度（留出任务栏空间）
        window_height = screen_height - 80
        
        # 计算居中位置
        x = (screen_width - window_width) // 2
        y = 0
        
        # 设置窗口位置
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    def init_database(self):
        """初始化SQLite数据库 - 新项目版本"""
        try:
            self.conn = sqlite3.connect('file_index.db', check_same_thread=False)
            cursor = self.conn.cursor()
            
            # 检查数据库是否需要重建
            if self._need_database_rebuild(cursor):
                print("检测到旧版本数据库，正在重建...")
                self._rebuild_database()
                return
            
            # 启用WAL模式提高并发性能
            cursor.execute('PRAGMA journal_mode=WAL')
            cursor.execute('PRAGMA synchronous=NORMAL')
            cursor.execute('PRAGMA cache_size=10000')
            cursor.execute('PRAGMA temp_store=MEMORY')
            
            # 设置数据库版本
            cursor.execute('PRAGMA user_version = 2')
            
            self._create_all_tables(cursor)
            self._create_all_indexes(cursor)
            
            self.conn.commit()
            print("数据库初始化完成")
            
        except Exception as e:
            print(f"数据库初始化失败: {e}")
            print("尝试重建数据库...")
            self._rebuild_database()
    
    def _need_database_rebuild(self, cursor):
        """检查是否需要重建数据库"""
        try:
            # 检查file_index表结构
            cursor.execute("PRAGMA table_info(file_index)")
            columns = [row[1] for row in cursor.fetchall()]
            
            required_columns = ['file_hash', 'indexed_time']
            for col in required_columns:
                if col not in columns:
                    return True
            
            # 检查folder_history表结构
            cursor.execute("PRAGMA table_info(folder_history)")
            columns = [row[1] for row in cursor.fetchall()]
            
            required_columns = ['total_size', 'index_status']
            for col in required_columns:
                if col not in columns:
                    return True
            
            return False
            
        except Exception:
            return True
    
    def _rebuild_database(self):
        """重建数据库"""
        try:
            # 关闭现有连接
            if hasattr(self, 'conn') and self.conn:
                self.conn.close()
            
            # 备份旧数据库
            import shutil
            import os
            if os.path.exists('file_index.db'):
                backup_name = f'file_index_backup_{int(time.time())}.db'
                shutil.copy2('file_index.db', backup_name)
                print(f"旧数据库已备份为: {backup_name}")
                
                # 删除旧数据库
                os.remove('file_index.db')
            
            # 创建新数据库
            self.conn = sqlite3.connect('file_index.db', check_same_thread=False)
            cursor = self.conn.cursor()
            
            # 启用WAL模式提高并发性能
            cursor.execute('PRAGMA journal_mode=WAL')
            cursor.execute('PRAGMA synchronous=NORMAL')
            cursor.execute('PRAGMA cache_size=10000')
            cursor.execute('PRAGMA temp_store=MEMORY')
            
            # 设置数据库版本
            cursor.execute('PRAGMA user_version = 2')
            
            self._create_all_tables(cursor)
            self._create_all_indexes(cursor)
            
            self.conn.commit()
            print("数据库重建完成")
            
        except Exception as e:
            print(f"数据库重建失败: {e}")
    
    def _create_all_tables(self, cursor):
        """创建所有表"""
        # 创建文件索引表 - 完整版本
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS file_index (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                file_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL DEFAULT 0,
                content_preview TEXT,
                keywords TEXT,
                file_hash TEXT,
                created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_modified TIMESTAMP NOT NULL,
                indexed_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建文件全文搜索虚拟表
        cursor.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS file_fts USING fts5(
                file_name, 
                content_preview, 
                keywords,
                content='file_index',
                content_rowid='id'
            )
        ''')
        
        # 创建FTS触发器
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS file_fts_insert AFTER INSERT ON file_index BEGIN
                INSERT INTO file_fts(rowid, file_name, content_preview, keywords) 
                VALUES (new.id, new.file_name, new.content_preview, new.keywords);
            END
        ''')
        
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS file_fts_delete AFTER DELETE ON file_index BEGIN
                INSERT INTO file_fts(file_fts, rowid, file_name, content_preview, keywords) 
                VALUES('delete', old.id, old.file_name, old.content_preview, old.keywords);
            END
        ''')
        
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS file_fts_update AFTER UPDATE ON file_index BEGIN
                INSERT INTO file_fts(file_fts, rowid, file_name, content_preview, keywords) 
                VALUES('delete', old.id, old.file_name, old.content_preview, old.keywords);
                INSERT INTO file_fts(rowid, file_name, content_preview, keywords) 
                VALUES (new.id, new.file_name, new.content_preview, new.keywords);
            END
        ''')
        
        # 创建对话记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建私有词库表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS private_knowledge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                keywords TEXT,
                created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建私有词库全文搜索表
        cursor.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(
                question, 
                answer, 
                keywords,
                content='private_knowledge',
                content_rowid='id'
            )
        ''')
        
        # 创建用户设置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT UNIQUE NOT NULL,
                setting_value TEXT,
                updated_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建文件夹历史表 - 完整版本
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS folder_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_path TEXT UNIQUE NOT NULL,
                file_count INTEGER DEFAULT 0,
                total_size INTEGER DEFAULT 0,
                added_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_indexed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                index_status TEXT DEFAULT 'completed'
            )
        ''')
        
        # 创建文件夹索引表 - 用于搜索文件夹
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS folder_index (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_path TEXT UNIQUE NOT NULL,
                folder_name TEXT NOT NULL,
                parent_path TEXT,
                depth INTEGER DEFAULT 0,
                file_count INTEGER DEFAULT 0,
                subfolder_count INTEGER DEFAULT 0,
                total_size INTEGER DEFAULT 0,
                created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_modified TIMESTAMP NOT NULL,
                indexed_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建文件夹全文搜索虚拟表
        cursor.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS folder_fts USING fts5(
                folder_name,
                folder_path,
                content='folder_index',
                content_rowid='id'
            )
        ''')
        
        # 创建文件夹FTS触发器
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS folder_fts_insert AFTER INSERT ON folder_index BEGIN
                INSERT INTO folder_fts(rowid, folder_name, folder_path) 
                VALUES (new.id, new.folder_name, new.folder_path);
            END
        ''')
        
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS folder_fts_delete AFTER DELETE ON folder_index BEGIN
                INSERT INTO folder_fts(folder_fts, rowid, folder_name, folder_path) 
                VALUES('delete', old.id, old.folder_name, old.folder_path);
            END
        ''')
        
        cursor.execute('''
            CREATE TRIGGER IF NOT EXISTS folder_fts_update AFTER UPDATE ON folder_index BEGIN
                INSERT INTO folder_fts(folder_fts, rowid, folder_name, folder_path) 
                VALUES('delete', old.id, old.folder_name, old.folder_path);
                INSERT INTO folder_fts(rowid, folder_name, folder_path) 
                VALUES (new.id, new.folder_name, new.folder_path);
            END
        ''')
    
    def _create_all_indexes(self, cursor):
        """创建所有索引"""
        try:
            # 主要搜索索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_name_lower ON file_index(LOWER(file_name))')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_type ON file_index(file_type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_path ON file_index(file_path)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_hash ON file_index(file_hash)')
            
            # 复合索引优化常见查询
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_type_name ON file_index(file_type, LOWER(file_name))')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_type_size ON file_index(file_type, file_size)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_modified_type ON file_index(last_modified DESC, file_type)')
            
            # 时间相关索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_last_modified ON file_index(last_modified DESC)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_indexed_time ON file_index(indexed_time DESC)')
            
            # 文件夹历史索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_folder_path ON folder_history(folder_path)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_last_indexed ON folder_history(last_indexed DESC)')
            
            # 文件夹索引相关索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_folder_name ON folder_index(LOWER(folder_name))')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_folder_parent ON folder_index(parent_path)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_folder_depth ON folder_index(depth)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_folder_modified ON folder_index(last_modified DESC)')
            
            print("数据库索引创建完成")
        except sqlite3.Error as e:
            print(f"创建索引时出错: {e}")
        print("数据库初始化完成")
        
        # 创建文件索引表 - 优化字段类型和约束
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS file_index (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT UNIQUE NOT NULL,
                file_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL DEFAULT 0,
                content_preview TEXT,
                keywords TEXT,
                file_hash TEXT,
                created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_modified TIMESTAMP NOT NULL,
                indexed_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("数据库初始化完成")
    
    def optimize_database(self):
        """优化数据库性能"""
        cursor = self.conn.cursor()
        
        try:
            print("开始优化数据库...")
            
            # 1. 清理无效的文件记录
            cursor.execute('''
                DELETE FROM file_index 
                WHERE file_path NOT IN (
                    SELECT file_path FROM file_index 
                    WHERE file_path IS NOT NULL 
                    GROUP BY file_path
                )
            ''')
            
            # 2. 重建FTS索引
            cursor.execute('INSERT INTO file_fts(file_fts) VALUES("rebuild")')
            
            # 3. 更新统计信息
            cursor.execute('ANALYZE')
            
            # 4. 清理碎片
            cursor.execute('VACUUM')
            
            # 5. 重新组织索引
            cursor.execute('REINDEX')
            
            self.conn.commit()
            print("数据库优化完成")
            
        except Exception as e:
            print(f"数据库优化失败: {e}")
    
    def get_database_stats(self):
        """获取数据库统计信息"""
        cursor = self.conn.cursor()
        
        try:
            # 文件统计
            cursor.execute('SELECT COUNT(*), SUM(file_size) FROM file_index')
            file_count, total_size = cursor.fetchone()
            
            # 文件类型统计
            cursor.execute('''
                SELECT file_type, COUNT(*), SUM(file_size) 
                FROM file_index 
                GROUP BY file_type 
                ORDER BY COUNT(*) DESC 
                LIMIT 10
            ''')
            type_stats = cursor.fetchall()
            
            # 文件夹统计
            cursor.execute('SELECT COUNT(*) FROM folder_history')
            folder_count = cursor.fetchone()[0]
            
            # 数据库大小
            cursor.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
            db_size = cursor.fetchone()[0]
            
            stats = {
                'file_count': file_count or 0,
                'total_size': total_size or 0,
                'folder_count': folder_count or 0,
                'db_size': db_size or 0,
                'type_stats': type_stats or []
            }
            
            return stats
            
        except Exception as e:
            print(f"获取数据库统计失败: {e}")
            return None
    
    def create_widgets(self):
        """创建主界面"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # 标题
        title_label = ttk.Label(main_frame, text="本地资料管理助手", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, pady=(0, 20))
        
        # 创建标签页控件
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # ==================== 标签页1：AI助手对话 ====================
        chat_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(chat_tab, text="💬 AI助手")
        
        chat_tab.columnconfigure(0, weight=1)
        chat_tab.rowconfigure(1, weight=1)
        
        # 模式选择区域
        mode_frame = ttk.Frame(chat_tab)
        mode_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(mode_frame, text="工作模式:").grid(row=0, column=0, padx=(0, 10))
        
        self.work_mode_var = tk.StringVar(value="offline")
        work_mode_combo = ttk.Combobox(mode_frame, textvariable=self.work_mode_var, 
                                      values=["offline-离线模式", "api-在线模式"], state="readonly", width=15)
        work_mode_combo.grid(row=0, column=1, padx=(0, 10))
        work_mode_combo.bind('<<ComboboxSelected>>', self.on_work_mode_change)
        
        # API模式选择（仅在线模式时显示）
        self.api_frame = ttk.Frame(mode_frame)
        self.api_frame.grid(row=0, column=2, padx=(10, 0))
        
        ttk.Label(self.api_frame, text="API模式:").grid(row=0, column=0, padx=(0, 5))
        self.mode_var = tk.StringVar(value="0")
        mode_combo = ttk.Combobox(self.api_frame, textvariable=self.mode_var, 
                                 values=["0-宽松模式", "1-精确模式"], state="readonly", width=15)
        mode_combo.grid(row=0, column=1, padx=(0, 10))
        mode_combo.bind('<<ComboboxSelected>>', self.on_mode_change)
        
        # 模式说明标签
        self.mode_label = ttk.Label(self.api_frame, text="回答率高", foreground="blue")
        self.mode_label.grid(row=0, column=2, padx=(0, 10))
        
        # 私有词库匹配模式（仅私有模式时显示）
        # self.priv_frame = ttk.Frame(self.api_frame)
        # self.priv_frame.grid(row=0, column=3, padx=(10, 0))
        
        # ttk.Label(self.priv_frame, text="匹配:").grid(row=0, column=0, padx=(0, 5))
        # self.priv_var = tk.StringVar(value="0")
        # priv_combo = ttk.Combobox(self.priv_frame, textvariable=self.priv_var,
        #                          values=["0-完整匹配", "1-智能匹配", "2-模糊匹配", "3-结尾匹配", "4-开头匹配"], 
        #                          state="readonly", width=15)
        # priv_combo.grid(row=0, column=1)
        # priv_combo.bind('<<ComboboxSelected>>', self.on_priv_mode_change)
        
        # 私有词库管理按钮
        # self.knowledge_btn = ttk.Button(self.api_frame, text="管理词库", command=self.open_knowledge_manager)
        # self.knowledge_btn.grid(row=0, column=4, padx=(10, 0))
        
        # 初始隐藏API相关控件
        self.api_frame.grid_remove()
        
        # 离线模式的私有词库控件
        self.offline_priv_frame = ttk.Frame(mode_frame)
        self.offline_priv_frame.grid(row=0, column=2, padx=(10, 0))
        
        ttk.Label(self.offline_priv_frame, text="词库匹配:").grid(row=0, column=0, padx=(0, 5))
        self.offline_priv_var = tk.StringVar(value="1")  # 默认智能匹配
        offline_priv_combo = ttk.Combobox(self.offline_priv_frame, textvariable=self.offline_priv_var,
                                         values=["0-完整匹配", "1-智能匹配", "2-模糊匹配", "3-结尾匹配", "4-开头匹配"], 
                                         state="readonly", width=15)
        offline_priv_combo.grid(row=0, column=1, padx=(0, 10))
        offline_priv_combo.bind('<<ComboboxSelected>>', self.on_offline_priv_mode_change)
        
        # 离线模式的词库管理按钮
        self.offline_knowledge_btn = ttk.Button(self.offline_priv_frame, text="管理词库", 
                                               command=lambda: self.root.after_idle(self.open_knowledge_manager))
        self.offline_knowledge_btn.grid(row=0, column=2, padx=(10, 0))
        
        # 主题切换
        ttk.Label(self.offline_priv_frame, text="主题:").grid(row=0, column=3, padx=(20, 5))
        self.theme_var = tk.StringVar(value="light")
        ttk.Radiobutton(self.offline_priv_frame, text="☀️", variable=self.theme_var, 
                       value="light", command=self.apply_theme).grid(row=0, column=4, padx=(0, 5))
        ttk.Radiobutton(self.offline_priv_frame, text="🌙", variable=self.theme_var, 
                       value="dark", command=self.apply_theme).grid(row=0, column=5)
        
        # 搜索结果筛选
        ttk.Label(self.offline_priv_frame, text="显示:").grid(row=0, column=6, padx=(20, 5))
        self.show_files_var = tk.BooleanVar(value=True)
        self.show_folders_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.offline_priv_frame, text="📄", variable=self.show_files_var).grid(row=0, column=7, padx=(0, 5))
        ttk.Checkbutton(self.offline_priv_frame, text="📁", variable=self.show_folders_var).grid(row=0, column=8)
        
        
        # 对话显示区域 - 恢复正常换行
        self.chat_display = scrolledtext.ScrolledText(chat_tab, wrap=tk.WORD, 
                                                     height=18, cursor="xterm")
        self.chat_display.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # 双击聊天记录区域解除自动聚焦，允许选择复制
        self.chat_display.bind("<Double-Button-1>", self.disable_auto_focus)
        
        # 配置为只读但可选择和复制文本
        # 阻止所有按键输入，但允许 Ctrl+C 复制和 Ctrl+A 全选
        def on_key_press(event):
            # 允许 Ctrl+C (复制) 和 Ctrl+A (全选)
            if event.state & 0x4 and event.keysym in ['c', 'C', 'a', 'A']:
                return
            # 允许选择相关的按键（方向键、Home、End等）
            if event.keysym in ['Left', 'Right', 'Up', 'Down', 'Home', 'End', 'Prior', 'Next', 'Shift_L', 'Shift_R']:
                return
            # 阻止其他所有按键（包括输入字符）
            return "break"
        
        self.chat_display.bind("<Key>", on_key_press)
        
        # 确保鼠标可以选择文本（不阻止默认的鼠标选择行为）
        # 只在特定标签上绑定点击事件，不影响普通文本选择
        
        # 配置超链接样式
        self.chat_display.tag_configure("hyperlink", foreground="blue", underline=True)
        self.chat_display.tag_bind("hyperlink", "<Button-1>", self.on_link_click)
        self.chat_display.tag_bind("hyperlink", "<Enter>", lambda e: self.chat_display.config(cursor="hand2"))
        self.chat_display.tag_bind("hyperlink", "<Leave>", lambda e: self.chat_display.config(cursor="xterm"))
        
        # 配置扩展按钮样式
        self.chat_display.tag_configure("expand_button", foreground="green", underline=True)
        self.chat_display.tag_bind("expand_button", "<Button-1>", self.on_expand_click)
        self.chat_display.tag_bind("expand_button", "<Enter>", lambda e: self.chat_display.config(cursor="hand2"))
        self.chat_display.tag_bind("expand_button", "<Leave>", lambda e: self.chat_display.config(cursor="xterm"))
        
        # 配置小字号样式
        self.chat_display.tag_configure("small_text", font=("Arial", 10), foreground="gray")
        
        # 输入区域
        input_frame = ttk.Frame(chat_tab)
        input_frame.grid(row=2, column=0, sticky=(tk.W, tk.E))
        input_frame.columnconfigure(0, weight=1)
        
        self.question_entry = ttk.Entry(input_frame, font=('Arial', 10))
        self.question_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        self.question_entry.bind('<Return>', self.send_question)
        self.question_entry.bind('<Up>', self.history_up)
        self.question_entry.bind('<Down>', self.history_down)
        self.question_entry.bind('<KeyPress>', self.on_key_press)
        self.question_entry.bind('<Escape>', self.clear_input)
        # 点击输入框时重新启用自动聚焦
        self.question_entry.bind('<Button-1>', self.enable_auto_focus)
        
        self.send_button = ttk.Button(input_frame, text="发送", command=self.send_question)
        self.send_button.grid(row=0, column=1, padx=(5, 0))
        
        # 清屏按钮
        self.clear_button = ttk.Button(input_frame, text="清屏", command=self.clear_chat)
        self.clear_button.grid(row=0, column=2, padx=(5, 0))
        
        # 快速排除/快速添加过滤器 - 使用标签页
        filter_notebook = ttk.Notebook(chat_tab)
        filter_notebook.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # ========== 快速添加标签页（默认显示）==========
        include_frame = ttk.Frame(filter_notebook, padding="5")
        filter_notebook.add(include_frame, text="快速添加")
        
        # 文件类型过滤区域
        type_label_frame = ttk.LabelFrame(include_frame, text="文件类型", padding="5")
        type_label_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 快速添加文件后缀复选框
        self.include_vars = {}
        quick_add_extensions = [
            ('pdf', 'PDF'),
            ('dwg', 'CAD'),
            ('dwl', 'DWL'),
            ('dwl2', 'DWL2'),
            ('doc', 'Word'),
            ('docx', 'Word'),
            ('xlsx', 'Excel'),
            ('xls', 'Excel')
        ]
        
        row = 0
        col = 0
        for ext, label in quick_add_extensions:
            var = tk.BooleanVar(value=False)
            self.include_vars[ext] = var
            cb = ttk.Checkbutton(type_label_frame, text=f"{label}({ext})", 
                                variable=var, 
                                command=lambda e=ext: self.update_quick_add_filter(e))
            cb.grid(row=row, column=col, padx=3, pady=2, sticky=tk.W)
            col += 1
            if col > 8:  # 每行9个
                col = 0
                row += 1
        
        # 文件夹过滤区域
        self.folder_label_frame = ttk.LabelFrame(include_frame, text="历史文件夹", padding="5")
        self.folder_label_frame.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # 动态加载历史文件夹复选框
        self.load_folder_filter_checkboxes()
        
        # ========== 快速排除标签页 ==========
        exclude_frame = ttk.Frame(filter_notebook, padding="5")
        filter_notebook.add(exclude_frame, text="快速排除")
        
        # 设置快速添加为默认标签页
        filter_notebook.select(0)
        
        # 常用文件后缀复选框
        self.exclude_vars = {}
        common_extensions = [
            ('bak', '备份'),
            ('tmp', '临时'),
            ('log', '日志'),
            ('old', '旧版'),
            ('draft', '草稿'),
            ('rar', 'RAR'),
            ('zip', 'ZIP'),
            ('pdf', 'PDF'),
            ('dwg', 'CAD'),
            ('dwl', 'DWL'),
            ('dwl2', 'DWL2'),
            ('doc', 'Word'),
            ('docx', 'Word'),
            ('xlsx', 'Excel'),
            ('xls', 'Excel')
        ]
        
        row = 0
        col = 0
        for idx, (ext, label) in enumerate(common_extensions):
            var = tk.BooleanVar(value=False)
            self.exclude_vars[ext] = var
            cb = ttk.Checkbutton(exclude_frame, text=f"{label}({ext})", 
                                variable=var, 
                                command=self.update_exclude_filters)
            cb.grid(row=row, column=col, padx=3, pady=2, sticky=tk.W)
            col += 1
            if col > 8:  # 每行9个
                col = 0
                row += 1
        
        # ==================== 标签页2：文件管理 ====================
        file_tab = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(file_tab, text="📁 文件管理")
        
        file_tab.columnconfigure(0, weight=1)
        file_tab.rowconfigure(1, weight=1)
        
        # 按钮区域
        btn_frame = ttk.Frame(file_tab)
        btn_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Button(btn_frame, text="添加文件", 
                  command=self.add_files).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(btn_frame, text="添加文件夹", 
                  command=self.add_folder).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(btn_frame, text="文件夹历史", 
                  command=self.show_folder_history).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(btn_frame, text="API KEY 配置", 
                  command=self.open_api_config).pack(side=tk.LEFT, padx=(0, 5))
        
        # 文件列表
        self.file_tree = ttk.Treeview(file_tab, columns=('size', 'type', 'modified'), 
                                     show='tree headings')
        self.file_tree.heading('#0', text='文件名')
        self.file_tree.heading('size', text='大小')
        self.file_tree.heading('type', text='类型')
        self.file_tree.heading('modified', text='修改时间')
        
        self.file_tree.column('#0', width=250)
        self.file_tree.column('size', width=80)
        self.file_tree.column('type', width=60)
        self.file_tree.column('modified', width=120)
        
        self.file_tree.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 绑定双击事件和右键菜单
        self.file_tree.bind('<Double-1>', self.on_file_tree_double_click)
        self.file_tree.bind('<Button-3>', self.show_context_menu)  # 右键菜单
        
        # 创建右键菜单
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="打开文件", command=self.open_selected_file)
        self.context_menu.add_command(label="打开文件夹", command=self.open_selected_folder)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="复制路径", command=self.copy_selected_path)
        self.context_menu.add_command(label="从索引中移除", command=self.remove_from_index)
        
        # 滚动条
        file_scrollbar = ttk.Scrollbar(file_tab, orient=tk.VERTICAL, command=self.file_tree.yview)
        file_scrollbar.grid(row=1, column=1, sticky=(tk.N, tk.S))
        self.file_tree.configure(yscrollcommand=file_scrollbar.set)
        
        # 底部状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, 
                              relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # 初始化对话
        welcome_msg = """你好！我是你的本地资料管理助手。当前为离线模式，支持：
1. 文件管理和搜索（支持 AND/OR 语法）
2. 数学计算
3. 时间日期查询
4. 单位转换
5. 文本处理
6. 私有词库问答（支持5种匹配模式，最高优先级）

💡 搜索语法：
• 空格分隔 = AND：搜索 报告 合同（同时包含）
• + 号连接 = OR：搜索 报告+合同（任意一个）
• 排除语法：搜索 报告 -草稿 -备份（排除文件名）
• 路径排除：搜索 报告 -L 旧版 测试（排除路径中包含"旧版"或"测试"）
• 混合使用：搜索 2024 报告+合同 -草稿 -L 备份

💡 快捷命令：
• help - 显示完整帮助
• 词库 - 打开词库管理
• 历史 - 文件夹历史
• key - API配置
• 离线/在线 - 切换工作模式
• ESC - 清空输入框"""
        self.add_chat_message("系统", welcome_msg)
    
    def save_user_setting(self, key, value):
        """保存用户设置"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO user_settings (setting_key, setting_value, updated_time)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (key, str(value)))
            self.conn.commit()
        except Exception as e:
            print(f"保存设置失败: {e}")
    
    def load_user_setting(self, key, default_value=None):
        """加载用户设置"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT setting_value FROM user_settings WHERE setting_key = ?', (key,))
            result = cursor.fetchone()
            if result:
                return result[0]
            return default_value
        except Exception as e:
            print(f"加载设置失败: {e}")
            return default_value
    
    def load_input_history(self):
        """加载输入历史记录"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                SELECT DISTINCT question FROM chat_history 
                WHERE question IS NOT NULL AND TRIM(question) != ''
                ORDER BY timestamp DESC 
                LIMIT 50
            ''')
            results = cursor.fetchall()
            self.input_history = [row[0] for row in results]
        except Exception as e:
            print(f"加载历史记录失败: {e}")
            self.input_history = []
    
    def save_to_history(self, question):
        """保存问题到历史记录"""
        question = question.strip()
        if not question:
            return
        
        # 如果问题已存在，先移除
        if question in self.input_history:
            self.input_history.remove(question)
        
        # 添加到开头
        self.input_history.insert(0, question)
        
        # 限制历史记录数量
        if len(self.input_history) > 50:
            self.input_history = self.input_history[:50]
        
        # 重置历史索引
        self.history_index = -1
        self.current_input = ""
    
    def on_key_press(self, event):
        """处理按键事件"""
        # 如果不是上下键，保存当前输入
        if event.keysym not in ['Up', 'Down']:
            if self.history_index == -1:
                self.current_input = self.question_entry.get()
    
    def history_up(self, event):
        """上键：显示上一条历史记录"""
        if not self.input_history:
            return "break"
        
        # 如果是第一次按上键，保存当前输入
        if self.history_index == -1:
            self.current_input = self.question_entry.get()
            self.history_index = 0
        else:
            # 向上翻历史
            if self.history_index < len(self.input_history) - 1:
                self.history_index += 1
        
        # 显示历史记录
        if self.history_index < len(self.input_history):
            self.question_entry.delete(0, tk.END)
            self.question_entry.insert(0, self.input_history[self.history_index])
        
        return "break"  # 阻止默认行为
    
    def history_down(self, event):
        """下键：显示下一条历史记录或恢复当前输入"""
        if not self.input_history or self.history_index == -1:
            return "break"
        
        if self.history_index > 0:
            # 向下翻历史
            self.history_index -= 1
            self.question_entry.delete(0, tk.END)
            self.question_entry.insert(0, self.input_history[self.history_index])
        else:
            # 恢复当前输入
            self.history_index = -1
            self.question_entry.delete(0, tk.END)
            self.question_entry.insert(0, self.current_input)
        
        return "break"  # 阻止默认行为
    
    def load_user_settings(self):
        """加载所有用户设置"""
        # 加载工作模式
        work_mode = self.load_user_setting('work_mode', 'offline')
        if work_mode in ['offline', 'api']:
            self.work_mode_var.set(f"{work_mode}-{'离线模式' if work_mode == 'offline' else '在线模式'}")
        
        # 加载API模式
        api_mode = self.load_user_setting('api_mode', '0')
        if api_mode in ['0', '1']:
            mode_names = {'0': '宽松模式', '1': '精确模式'}
            self.mode_var.set(f"{api_mode}-{mode_names[api_mode]}")
        
        # 加载离线私有匹配模式
        offline_priv_mode = self.load_user_setting('offline_priv_mode', '1')
        if offline_priv_mode in ['0', '1', '2', '3', '4']:
            mode_names = {'0': '完整匹配', '1': '智能匹配', '2': '模糊匹配', '3': '结尾匹配', '4': '开头匹配'}
            self.offline_priv_var.set(f"{offline_priv_mode}-{mode_names[offline_priv_mode]}")
        
        # 加载主题设置
        theme = self.load_user_setting('theme', 'light')
        if theme in ['light', 'dark']:
            self.theme_var.set(theme)
            # 延迟应用主题，确保界面已完全初始化
            self.root.after(150, self.apply_theme)
        
        # 应用工作模式设置
        self.root.after(50, self._apply_work_mode_settings)
    
    def _apply_work_mode_settings(self):
        """应用工作模式设置"""
        # 触发工作模式变更事件以更新界面
        self.on_work_mode_change()
        self.on_mode_change()
    
    def update_exclude_filters(self):
        """更新排除过滤器，自动添加到输入框"""
        # 获取当前输入框内容
        current_text = self.question_entry.get().strip()
        
        # 移除现有的排除语法部分
        if ' -' in current_text:
            base_text = current_text.split(' -')[0].strip()
        else:
            base_text = current_text
        
        # 收集选中的排除项
        exclude_items = []
        for ext, var in self.exclude_vars.items():
            if var.get():
                exclude_items.append(ext)
        
        # 构建新的输入文本
        if exclude_items:
            new_text = f"{base_text} -{' '.join(exclude_items)}"
        else:
            new_text = base_text
        
        # 更新输入框
        self.question_entry.delete(0, tk.END)
        self.question_entry.insert(0, new_text)
        self.question_entry.focus_set()
    
    def update_quick_add_filter(self, ext):
        """更新快速添加过滤器 - 只记录状态，不修改输入框"""
        # 不做任何操作，只是让复选框状态改变
        pass
    
    def load_folder_filter_checkboxes(self):
        """动态加载历史文件夹复选框"""
        # 清空现有复选框
        for widget in self.folder_label_frame.winfo_children():
            widget.destroy()
        
        self.folder_filter_vars.clear()
        
        # 从数据库查询历史文件夹
        cursor = self.conn.cursor()
        
        # 先更新所有文件夹的文件计数
        cursor.execute('SELECT folder_path FROM folder_history')
        folders = cursor.fetchall()
        
        for (folder_path,) in folders:
            # 统计该文件夹下的文件数量
            cursor.execute('''
                SELECT COUNT(*) 
                FROM file_index 
                WHERE file_path LIKE ?
            ''', (f'{folder_path}%',))
            actual_count = cursor.fetchone()[0]
            
            # 更新 folder_history 表
            cursor.execute('''
                UPDATE folder_history 
                SET file_count = ? 
                WHERE folder_path = ?
            ''', (actual_count, folder_path))
        
        self.conn.commit()
        
        # 重新查询历史文件夹（带正确的文件计数）
        cursor.execute('''
            SELECT folder_path, file_count 
            FROM folder_history 
            ORDER BY last_indexed DESC
        ''')
        
        folders = cursor.fetchall()
        
        if not folders:
            # 没有历史文件夹
            ttk.Label(self.folder_label_frame, text="暂无历史文件夹", 
                     foreground="gray").grid(row=0, column=0, padx=3, pady=2)
            return
        
        # 添加全选/清除按钮
        control_frame = ttk.Frame(self.folder_label_frame)
        control_frame.grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=(0, 5))
        
        ttk.Button(control_frame, text="全选", 
                  command=self.select_all_folders, 
                  width=8).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="清除", 
                  command=self.clear_all_folders, 
                  width=8).pack(side=tk.LEFT)
        
        # 创建复选框（从第1行开始，第0行是控制按钮）
        row = 1
        col = 0
        for folder_path, file_count in folders:
            # 提取文件夹名称（最后一级目录）
            import os
            folder_name = os.path.basename(folder_path) or folder_path
            
            var = tk.BooleanVar(value=True)
            self.folder_filter_vars[folder_path] = var
            
            # 显示文件夹名称和文件数量
            cb = ttk.Checkbutton(self.folder_label_frame, 
                                text=f"{folder_name} ({file_count}个文件)", 
                                variable=var, 
                                command=self.update_folder_filter)
            cb.grid(row=row, column=col, padx=3, pady=2, sticky=tk.W)
            
            col += 1
            if col > 4:  # 每行5个
                col = 0
                row += 1
    
    def select_all_folders(self):
        """全选所有历史文件夹"""
        for var in self.folder_filter_vars.values():
            var.set(True)
        self.update_folder_filter()
    
    def clear_all_folders(self):
        """清除所有历史文件夹选择"""
        for var in self.folder_filter_vars.values():
            var.set(False)
        self.update_folder_filter()
    
    def update_folder_filter(self):
        """更新文件夹过滤器 - 记录选中的文件夹"""
        # 获取选中的文件夹路径
        self.selected_folders = [path for path, var in self.folder_filter_vars.items() if var.get()]
    
    def _display_quick_add_results(self, rows, included_types):
        """在聊天区域显示快速添加结果"""
        if not rows:
            self.add_chat_message("系统", f"未找到 {', '.join(included_types)} 类型的文件")
            return
        
        # 构建结果消息
        type_labels = ', '.join(included_types)
        result_msg = f"找到 {len(rows)} 个 {type_labels} 文件：\n\n"
        
        for file_path, file_name, file_type, file_size, last_modified in rows[:100]:  # 最多显示100个
            size_str = self._format_size(file_size)
            result_msg += f"• {file_name} ({size_str})\n"
        
        if len(rows) > 100:
            result_msg += f"\n... 还有 {len(rows) - 100} 个文件"
        
        self.add_chat_message("系统", result_msg)
    
    def on_work_mode_change(self, event=None):
            """工作模式切换事件"""
            mode = self.work_mode_var.get().split('-')[0]

            # 保存工作模式设置
            self.save_user_setting('work_mode', mode)

            if mode == "offline":
                self.api_frame.grid_remove()
                self.offline_priv_frame.grid()
                if event:  # 只有用户主动切换时才显示消息
                    self.add_chat_message("系统", "已切换到离线模式，支持本地私有词库匹配。")
            elif mode == "api":
                self.offline_priv_frame.grid_remove()
                self.api_frame.grid()
                if event:  # 只有用户主动切换时才显示消息
                    self.add_chat_message("系统", "已切换到在线模式，可使用天行API功能。")


    
    def on_mode_change(self, event=None):
        """模式切换事件"""
        mode = self.mode_var.get().split('-')[0]  # 提取数字部分
        
        # 保存API模式设置
        self.save_user_setting('api_mode', mode)
        
        if mode == "0":
            self.mode_label.config(text="回答率高")
        elif mode == "1":
            self.mode_label.config(text="相关性高")
    
    def on_offline_priv_mode_change(self, event=None):
        """离线私有匹配模式切换事件"""
        mode = self.offline_priv_var.get().split('-')[0]
        self.save_user_setting('offline_priv_mode', mode)
    
    def open_knowledge_manager(self):
        """打开私有词库管理窗口"""
        # 使用一个简单的标志来防止重复调用
        if hasattr(self, '_opening_knowledge_manager') and self._opening_knowledge_manager:
            return
        
        self._opening_knowledge_manager = True
        
        try:
            # 检查是否已经有词库管理窗口打开
            if hasattr(self, '_knowledge_window') and self._knowledge_window is not None:
                try:
                    if self._knowledge_window.winfo_exists():
                        self._knowledge_window.lift()
                        self._knowledge_window.focus_force()
                        return
                except (tk.TclError, AttributeError):
                    self._knowledge_window = None
            
            # 创建新的词库管理窗口
            knowledge_manager = KnowledgeManager(self, self.conn)
            self._knowledge_window = knowledge_manager.window
            
            # 设置窗口关闭时的回调
            def on_window_close():
                self._knowledge_window = None
                knowledge_manager.window.destroy()
            
            knowledge_manager.window.protocol("WM_DELETE_WINDOW", on_window_close)
            
        except Exception as e:
            messagebox.showerror("错误", f"无法打开词库管理窗口: {str(e)}")
        finally:
            # 延迟重置标志，防止快速连续点击
            self.root.after(500, lambda: setattr(self, '_opening_knowledge_manager', False))
    
    def show_folder_history(self):
        """显示已添加的文件夹历史"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT folder_path, file_count, added_time, last_indexed 
            FROM folder_history 
            ORDER BY last_indexed DESC
        ''')
        folders = cursor.fetchall()
        
        if not folders:
            messagebox.showinfo("文件夹历史", "还没有添加过任何文件夹。")
            return
        
        # 创建历史窗口
        history_window = tk.Toplevel(self.root)
        history_window.title("文件夹历史")
        history_window.geometry("800x500")
        history_window.transient(self.root)
        
        # 居中显示
        history_window.update_idletasks()
        x = (history_window.winfo_screenwidth() - 800) // 2
        y = (history_window.winfo_screenheight() - 500) // 2
        history_window.geometry(f"800x500+{x}+{y}")
        
        # 应用主题到历史窗口（在窗口完全初始化后）
        self._apply_theme_to_window(history_window)
        
        # 绑定 ESC 键关闭窗口（在窗口创建后设置）
        history_window.bind('<Escape>', lambda e: history_window.destroy())
        # 设置焦点到窗口
        history_window.focus_set()
        
        main_frame = ttk.Frame(history_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="已添加的文件夹", font=('Arial', 12, 'bold')).pack(pady=(0, 10))
        
        # 创建容器框架
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建列表
        columns = ('folder', 'count', 'last_indexed')
        tree = ttk.Treeview(content_frame, columns=columns, show='headings', height=15)
        
        tree.heading('folder', text='文件夹路径')
        tree.heading('count', text='文件数')
        tree.heading('last_indexed', text='最后索引时间')
        
        tree.column('folder', width=400)
        tree.column('count', width=60)
        tree.column('last_indexed', width=130)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(content_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.LEFT, fill=tk.Y)
        
        # 填充数据
        for folder_path, file_count, added_time, last_indexed in folders:
            time_str = last_indexed[:16] if last_indexed else added_time[:16]
            tree.insert('', 'end', values=(folder_path, file_count, time_str), tags=(folder_path,))
        
        # 按钮区域（竖排）
        btn_frame = ttk.Frame(content_frame, padding="5")
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y)
        
        def reindex_selected():
            """重新索引选中的文件夹"""
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("提示", "请先选择要重新索引的文件夹")
                return
            
            folder_path = tree.item(selection[0])['tags'][0]
            if os.path.exists(folder_path):
                history_window.destroy()
                self.status_var.set("正在重新索引文件夹...")
                threading.Thread(target=self._index_folder, args=(folder_path,), daemon=True).start()
            else:
                messagebox.showerror("错误", f"文件夹不存在：\n{folder_path}")
        
        def remove_selected():
            """从历史中移除选中的文件夹"""
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("提示", "请先选择要移除的文件夹")
                return
            
            folder_path = tree.item(selection[0])['tags'][0]
            if messagebox.askyesno("确认", f"确定要从历史中移除该文件夹吗？\n\n{folder_path}\n\n注意：这不会删除已索引的文件记录。"):
                cursor.execute('DELETE FROM folder_history WHERE folder_path = ?', (folder_path,))
                self.conn.commit()
                tree.delete(selection[0])
                messagebox.showinfo("成功", "已从历史中移除")
        
        ttk.Button(btn_frame, text="重新索引", command=reindex_selected, width=12).pack(pady=(0, 5))
        ttk.Button(btn_frame, text="从历史移除", command=remove_selected, width=12).pack(pady=(0, 5))
        ttk.Button(btn_frame, text="关闭", command=history_window.destroy, width=12).pack()
    
    def add_files(self):
        """添加文件到索引"""
        files = filedialog.askopenfilenames(
            title="选择要添加的文件",
            filetypes=[
                ("所有文件", "*.*"),
                ("文本文件", "*.txt"),
                ("Word文档", "*.docx;*.doc"),
                ("PDF文件", "*.pdf"),
                ("Excel文件", "*.xlsx;*.xls"),
                ("图片文件", "*.jpg;*.jpeg;*.png;*.gif;*.bmp")
            ]
        )
        
        if files:
            self.status_var.set("正在索引文件...")
            threading.Thread(target=self._index_files, args=(files,), daemon=True).start()
    
    def add_folder(self):
        """添加文件夹到索引"""
        folder = filedialog.askdirectory(title="选择要添加的文件夹")
        if folder:
            # 规范化路径
            folder = os.path.abspath(folder)
            
            # 检查是否已经添加过
            cursor = self.conn.cursor()
            cursor.execute('SELECT folder_path, last_indexed FROM folder_history WHERE folder_path = ?', (folder,))
            existing = cursor.fetchone()
            
            if existing:
                # 文件夹已存在，询问是否重新索引
                last_indexed = existing[1]
                response = messagebox.askyesno(
                    "文件夹已存在", 
                    f"该文件夹已在 {last_indexed} 添加过索引。\n\n是否重新索引该文件夹？\n\n注意：重新索引会清除该文件夹的旧索引记录，然后重新扫描所有文件。"
                )
                if not response:
                    return
            
            self.status_var.set("正在扫描文件夹...")
            threading.Thread(target=self._index_folder, args=(folder,), daemon=True).start()
    
    def _index_files(self, files, folder_path=None):
        """索引文件（后台线程）- 优化版本"""
        cursor = self.conn.cursor()
        indexed_count = 0
        total_size = 0
        
        # 开始事务提高性能
        cursor.execute('BEGIN TRANSACTION')
        
        try:
            for file_path in files:
                try:
                    if os.path.exists(file_path):
                        file_name = os.path.basename(file_path)
                        file_type = os.path.splitext(file_name)[1].lower()
                        file_size = os.path.getsize(file_path)
                        last_modified = datetime.fromtimestamp(os.path.getmtime(file_path))
                        
                        # 计算文件哈希值用于去重和变更检测
                        file_hash = self._calculate_file_hash(file_path)
                        
                        # 检查文件是否已存在且未变更
                        cursor.execute('''
                            SELECT file_hash, last_modified FROM file_index 
                            WHERE file_path = ?
                        ''', (file_path,))
                        existing = cursor.fetchone()
                        
                        # 如果文件未变更则跳过
                        if existing and existing[0] == file_hash:
                            continue
                        
                        # 读取文件内容预览
                        content_preview = self._get_file_preview(file_path, file_type)
                        keywords = self._extract_keywords(file_name, content_preview)
                        
                        # 插入或更新数据库
                        cursor.execute('''
                            INSERT OR REPLACE INTO file_index 
                            (file_path, file_name, file_type, file_size, content_preview, 
                             keywords, file_hash, last_modified, indexed_time)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                        ''', (file_path, file_name, file_type, file_size, content_preview, 
                              keywords, file_hash, last_modified))
                        
                        indexed_count += 1
                        total_size += file_size
                        
                        # 每处理100个文件提交一次，避免长时间锁定
                        if indexed_count % 100 == 0:
                            cursor.execute('COMMIT')
                            cursor.execute('BEGIN TRANSACTION')
                            print(f"已索引 {indexed_count} 个文件...")
                        
                except Exception as e:
                    print(f"索引文件 {file_path} 时出错: {e}")
                    continue
            
            # 提交最终事务
            cursor.execute('COMMIT')
            
            # 如果是文件夹索引，更新文件夹历史
            if folder_path:
                try:
                    cursor.execute('''
                        INSERT OR REPLACE INTO folder_history 
                        (folder_path, file_count, total_size, last_indexed, index_status)
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP, 'completed')
                    ''', (folder_path, indexed_count, total_size))
                    self.conn.commit()
                except Exception as e:
                    print(f"更新文件夹历史失败: {e}")
            
            # 优化数据库
            cursor.execute('ANALYZE')
            self.conn.commit()
            
        except Exception as e:
            cursor.execute('ROLLBACK')
            print(f"索引过程出错: {e}")
        
        # 更新界面
        self.root.after(0, lambda: self._update_after_indexing(indexed_count, folder_path))
        print(f"索引完成: {indexed_count} 个文件, 总大小: {self._format_size(total_size)}")
    
    def _calculate_file_hash(self, file_path):
        """计算文件哈希值"""
        import hashlib
        try:
            hash_md5 = hashlib.md5()
            # 只读取文件的前1MB来计算哈希，提高性能
            with open(file_path, "rb") as f:
                chunk = f.read(1024 * 1024)  # 1MB
                hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            # 如果无法读取文件，使用文件路径和修改时间作为标识
            return hashlib.md5(f"{file_path}{os.path.getmtime(file_path)}".encode()).hexdigest()
    
    def _format_size(self, size_bytes):
        """格式化文件大小显示"""
        if size_bytes < 1024:
            return f"{size_bytes}B"
        elif size_bytes < 1024*1024:
            return f"{size_bytes//1024}KB"
        elif size_bytes < 1024*1024*1024:
            return f"{size_bytes//(1024*1024)}MB"
        else:
            return f"{size_bytes//(1024*1024*1024)}GB"
    
    def _index_folder(self, folder_path):
        """索引文件夹（后台线程）- 优化版本，同时索引文件和文件夹"""
        cursor = self.conn.cursor()
        
        # 更新文件夹状态为正在索引
        cursor.execute('''
            INSERT OR REPLACE INTO folder_history 
            (folder_path, file_count, total_size, last_indexed, index_status)
            VALUES (?, 0, 0, CURRENT_TIMESTAMP, 'indexing')
        ''', (folder_path,))
        self.conn.commit()
        
        # 获取所有文件和文件夹，支持排除过滤器
        files = []
        folders = []
        excluded_extensions = {'.tmp', '.log', '.cache', '.bak', '.swp', '.DS_Store'}
        excluded_dirs = {'__pycache__', '.git', '.svn', 'node_modules', '.vscode'}
        
        try:
            for root, dirs, filenames in os.walk(folder_path):
                # 过滤掉不需要的目录
                dirs[:] = [d for d in dirs if d not in excluded_dirs]
                
                # 索引当前文件夹
                if root != folder_path or len(os.listdir(root)) > 0:  # 不索引空的根文件夹
                    folders.append(root)
                
                # 索引文件
                for filename in filenames:
                    file_ext = os.path.splitext(filename)[1].lower()
                    if file_ext not in excluded_extensions:
                        files.append(os.path.join(root, filename))
            
            print(f"找到 {len(files)} 个文件和 {len(folders)} 个文件夹待索引")
            
            # 批量索引文件夹
            self._index_folders(folders, folder_path)
            
            # 批量索引文件
            self._index_files(files, folder_path)
            
            # 清理已删除的文件和文件夹记录
            self._cleanup_deleted_items(folder_path)
            
        except Exception as e:
            print(f"扫描文件夹 {folder_path} 时出错: {e}")
            # 更新状态为失败
            cursor.execute('''
                UPDATE folder_history 
                SET index_status = 'failed' 
                WHERE folder_path = ?
            ''', (folder_path,))
            self.conn.commit()
    
    def _index_folders(self, folders, root_folder_path):
        """索引文件夹列表 - 支持增量更新"""
        cursor = self.conn.cursor()
        indexed_count = 0
        updated_count = 0
        skipped_count = 0
        
        # 开始事务提高性能
        cursor.execute('BEGIN TRANSACTION')
        
        try:
            for folder_path in folders:
                try:
                    if os.path.exists(folder_path):
                        folder_name = os.path.basename(folder_path)
                        parent_path = os.path.dirname(folder_path)
                        
                        # 计算文件夹深度
                        depth = folder_path.replace(root_folder_path, '').count(os.sep)
                        
                        # 获取文件夹的最后修改时间
                        last_modified = datetime.fromtimestamp(os.path.getmtime(folder_path))
                        
                        # 检查文件夹是否已存在且未变更
                        cursor.execute('''
                            SELECT last_modified, file_count, subfolder_count, total_size 
                            FROM folder_index WHERE folder_path = ?
                        ''', (folder_path,))
                        existing = cursor.fetchone()
                        
                        # 统计文件夹信息
                        file_count = 0
                        subfolder_count = 0
                        total_size = 0
                        
                        try:
                            for item in os.listdir(folder_path):
                                item_path = os.path.join(folder_path, item)
                                if os.path.isfile(item_path):
                                    file_count += 1
                                    total_size += os.path.getsize(item_path)
                                elif os.path.isdir(item_path):
                                    subfolder_count += 1
                        except PermissionError:
                            pass  # 跳过无权限访问的文件夹
                        
                        # 检查是否需要更新
                        need_update = True
                        if existing:
                            existing_modified, existing_file_count, existing_subfolder_count, existing_total_size = existing
                            # 如果修改时间、文件数量、子文件夹数量都没变，则跳过
                            if (str(last_modified) == existing_modified and 
                                file_count == existing_file_count and 
                                subfolder_count == existing_subfolder_count):
                                need_update = False
                                skipped_count += 1
                        
                        if need_update:
                            # 插入或更新数据库
                            cursor.execute('''
                                INSERT OR REPLACE INTO folder_index 
                                (folder_path, folder_name, parent_path, depth, file_count, 
                                 subfolder_count, total_size, last_modified, indexed_time)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                            ''', (folder_path, folder_name, parent_path, depth, file_count, 
                                  subfolder_count, total_size, last_modified))
                            
                            if existing:
                                updated_count += 1
                            else:
                                indexed_count += 1
                        
                        # 每处理50个文件夹提交一次
                        if (indexed_count + updated_count + skipped_count) % 50 == 0:
                            cursor.execute('COMMIT')
                            cursor.execute('BEGIN TRANSACTION')
                            print(f"已处理 {indexed_count + updated_count + skipped_count} 个文件夹...")
                        
                except Exception as e:
                    print(f"索引文件夹 {folder_path} 时出错: {e}")
                    continue
            
            # 提交最终事务
            cursor.execute('COMMIT')
            print(f"文件夹索引完成: 新增 {indexed_count} 个, 更新 {updated_count} 个, 跳过 {skipped_count} 个")
            
        except Exception as e:
            cursor.execute('ROLLBACK')
            print(f"文件夹索引过程出错: {e}")
    
    def _cleanup_deleted_items(self, folder_path):
        """清理已删除的文件和文件夹记录"""
        cursor = self.conn.cursor()
        deleted_files = 0
        deleted_folders = 0
        
        try:
            # 清理已删除的文件
            cursor.execute('SELECT file_path FROM file_index WHERE file_path LIKE ?', (f"{folder_path}%",))
            indexed_files = cursor.fetchall()
            
            for (file_path,) in indexed_files:
                if not os.path.exists(file_path):
                    cursor.execute('DELETE FROM file_index WHERE file_path = ?', (file_path,))
                    deleted_files += 1
            
            # 清理已删除的文件夹
            cursor.execute('SELECT folder_path FROM folder_index WHERE folder_path LIKE ?', (f"{folder_path}%",))
            indexed_folders = cursor.fetchall()
            
            for (folder_path_db,) in indexed_folders:
                if not os.path.exists(folder_path_db):
                    cursor.execute('DELETE FROM folder_index WHERE folder_path = ?', (folder_path_db,))
                    deleted_folders += 1
            
            self.conn.commit()
            
            if deleted_files > 0 or deleted_folders > 0:
                print(f"清理完成: 删除 {deleted_files} 个文件记录, {deleted_folders} 个文件夹记录")
                
        except Exception as e:
            print(f"清理已删除项目时出错: {e}")
    
    def _get_file_preview(self, file_path, file_type):
        """获取文件类型标识（不读取文件内容，提升索引速度）"""
        # 只返回文件类型标识，不读取文件内容
        if file_type:
            return f"[{file_type[1:].upper()}文件]"
        else:
            return "[未知类型文件]"
    
    def _extract_keywords(self, filename, content):
        """从文件名提取关键词（不从内容提取，提升索引速度）"""
        keywords = []
        
        # 只从文件名提取关键词
        name_without_ext = os.path.splitext(filename)[0]
        # 将下划线、横线、点号等分隔符替换为空格，然后分词
        name_parts = name_without_ext.replace('_', ' ').replace('-', ' ').replace('.', ' ').split()
        keywords.extend(name_parts)
        
        return ' '.join(keywords)
    
    def _update_after_indexing(self, count, folder_path=None):
        """索引完成后更新界面和显示统计"""
        # 重新加载文件列表
        self.load_indexed_files()
        
        # 显示索引统计
        if folder_path:
            stats = self.get_indexing_stats(folder_path)
            if stats:
                folder_name = os.path.basename(folder_path)
                stats_msg = (f"成功索引文件夹 '{folder_name}'！\n"
                           f"📄 文件: {stats['total_files']} 个 ({self._format_size(stats['total_file_size'])})\n"
                           f"📁 文件夹: {stats['total_folders']} 个\n"
                           f"📂 路径: {folder_path}\n\n"
                           f"现在你可以搜索这些文件和文件夹了。")
                self.add_chat_message("系统", stats_msg)
                self.status_var.set(f"索引完成！{stats['total_files']} 个文件，{stats['total_folders']} 个文件夹")
            else:
                folder_name = os.path.basename(folder_path)
                self.add_chat_message("系统", f"成功索引文件夹 '{folder_name}'，共 {count} 个项目！\n路径：{folder_path}\n\n现在你可以搜索这些文件了。")
                self.status_var.set(f"已索引 {count} 个项目")
        else:
            self.add_chat_message("系统", f"成功索引了 {count} 个文件！现在你可以询问关于这些文件的问题了。")
            self.status_var.set(f"已索引 {count} 个文件")
    
    def get_indexing_stats(self, folder_path):
        """获取指定文件夹的索引统计信息"""
        cursor = self.conn.cursor()
        
        try:
            # 统计文件
            cursor.execute('''
                SELECT COUNT(*), SUM(file_size) 
                FROM file_index 
                WHERE file_path LIKE ?
            ''', (f"{folder_path}%",))
            file_result = cursor.fetchone()
            total_files = file_result[0] or 0
            total_file_size = file_result[1] or 0
            
            # 统计文件夹
            cursor.execute('''
                SELECT COUNT(*) 
                FROM folder_index 
                WHERE folder_path LIKE ?
            ''', (f"{folder_path}%",))
            folder_result = cursor.fetchone()
            total_folders = folder_result[0] or 0
            
            return {
                'total_files': total_files,
                'total_file_size': total_file_size,
                'total_folders': total_folders
            }
            
        except Exception as e:
            print(f"获取索引统计失败: {e}")
            return None
    
    def start_background_loading(self):
        """UI稳定后开始后台加载文件列表"""
        import threading
        
        def load_in_background():
            try:
                cursor = self.conn.cursor()
                cursor.execute('SELECT COUNT(*) FROM file_index')
                self.total_files = cursor.fetchone()[0]
                
                if self.total_files == 0:
                    self.root.after(0, lambda: self._show_empty_file_list())
                    self.files_loaded = True
                    return
                
                # 显示加载提示
                self.root.after(0, lambda: self._show_loading_hint())
                
                # 分批加载，每批50000条
                batch_size = 50000
                loaded = 0
                
                while loaded < self.total_files:
                    cursor.execute('''
                        SELECT file_path, file_name, file_type, file_size, last_modified 
                        FROM file_index 
                        ORDER BY file_name
                        LIMIT ? OFFSET ?
                    ''', (batch_size, loaded))
                    
                    rows = cursor.fetchall()
                    if not rows:
                        break
                    
                    # 更新进度
                    loaded += len(rows)
                    self.loading_progress = int((loaded / self.total_files) * 100)
                    
                    # 在主线程更新UI
                    self.root.after(0, lambda r=rows, l=loaded: self._append_file_batch(r, l))
                    
                    # 避免占用太多CPU
                    import time
                    time.sleep(0.01)
                
                self.files_loaded = True
                self.root.after(0, lambda: self.status_var.set(f"就绪 - 已加载 {self.total_files:,} 个文件"))
                
            except Exception as e:
                self.root.after(0, lambda: self.status_var.set(f"后台加载失败: {e}"))
        
        thread = threading.Thread(target=load_in_background, daemon=True)
        thread.start()
    
    def _show_empty_file_list(self):
        """显示空文件列表"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        self.file_tree.insert('', 'end', text='📂 暂无索引文件', values=('', '', ''))
        self.file_tree.insert('', 'end', text='💡 点击"添加文件"或"添加文件夹"开始', values=('', '', ''))
        self.status_var.set("就绪 - 暂无索引文件")
    
    def _show_loading_hint(self):
        """显示加载提示"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        self.file_tree.insert('', 'end', text='⏳ 正在后台加载文件索引...', values=('', '', ''))
        self.file_tree.insert('', 'end', text='💡 您可以直接使用搜索功能', values=('', '', ''))
        self.status_var.set(f"后台加载中... 0%")
    
    def _append_file_batch(self, rows, loaded_count):
        """追加一批文件到列表"""
        # 首次加载时清空提示
        if loaded_count <= len(rows):
            for item in self.file_tree.get_children():
                self.file_tree.delete(item)
        
        for row in rows:
            file_path, file_name, file_type, file_size, last_modified = row
            size_str = self._format_size(file_size)
            modified_str = last_modified[:16] if last_modified else ""
            
            self.file_tree.insert('', 'end', text=file_name, 
                                 values=(size_str, file_type, modified_str),
                                 tags=(file_path,))
        
        # 更新状态
        self.status_var.set(f"后台加载中... {self.loading_progress}% ({loaded_count:,}/{self.total_files:,})")
    
    def load_indexed_files(self):
        """兼容旧代码 - 立即加载文件列表"""
        if not self.files_loaded:
            self.start_background_loading()
    
    def _show_empty_state(self):
        """显示空状态"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        self.file_tree.insert('', 'end', text='📂 暂无索引文件', 
                             values=('', '', ''))
        self.file_tree.insert('', 'end', text='💡 点击"添加文件"或"添加文件夹"开始', 
                             values=('', '', ''))
        self.status_var.set("就绪 - 暂无索引文件")
    
    def _show_statistics_mode(self, total_count):
        """显示统计模式（数据量大时）"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        cursor = self.conn.cursor()
        
        # 获取统计信息
        cursor.execute('''
            SELECT 
                COUNT(*) as total_files,
                SUM(file_size) as total_size,
                COUNT(DISTINCT file_type) as file_types
            FROM file_index
        ''')
        total_files, total_size, file_types = cursor.fetchone()
        
        # 显示统计信息
        self.file_tree.insert('', 'end', text='📊 数据库统计信息', 
                             values=(
                                 f'{total_files:,} 个文件',
                                 f'{file_types} 种类型',
                                 self._format_size(total_size or 0)
                             ))
        
        self.file_tree.insert('', 'end', text='', values=('', '', ''))
        
        # 显示最近修改的文件（前100个）
        cursor.execute('''
            SELECT file_path, file_name, file_type, file_size, last_modified 
            FROM file_index 
            ORDER BY last_modified DESC 
            LIMIT 100
        ''')
        
        self.file_tree.insert('', 'end', text='📅 最近修改的文件 (前100个)', 
                             values=('', '', ''))
        
        for row in cursor.fetchall():
            file_path, file_name, file_type, file_size, last_modified = row
            size_str = self._format_size(file_size)
            modified_str = last_modified[:16] if last_modified else ""
            
            self.file_tree.insert('', 'end', text=f"  {file_name}", 
                                 values=(size_str, file_type, modified_str),
                                 tags=(file_path,))
        
        self.file_tree.insert('', 'end', text='', values=('', '', ''))
        self.file_tree.insert('', 'end', text='💡 提示：数据量较大，仅显示最近文件', 
                             values=('', '', ''))
        self.file_tree.insert('', 'end', text='💡 使用搜索功能快速查找文件', 
                             values=('', '', ''))
        
        self.status_var.set(f"已加载 - 数据库包含 {total_files:,} 个文件（显示最近100个）")
    
    def _update_file_tree_full(self, rows, total_count):
        """更新文件树（完整模式）"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        for row in rows:
            file_path, file_name, file_type, file_size, last_modified = row
            size_str = self._format_size(file_size)
            modified_str = last_modified[:16] if last_modified else ""
            
            self.file_tree.insert('', 'end', text=file_name, 
                                 values=(size_str, file_type, modified_str),
                                 tags=(file_path,))
        
        self.status_var.set(f"已加载 {total_count:,} 个文件")
    
    def _show_load_error(self, error_msg):
        """显示加载错误"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        self.file_tree.insert('', 'end', text=f'❌ 加载失败: {error_msg}', 
                             values=('', '', ''))
        self.status_var.set(f"加载失败: {error_msg}")
    
    def on_file_tree_double_click(self, event):
        """处理文件树双击事件"""
        selection = self.file_tree.selection()
        if selection:
            item = selection[0]
            tags = self.file_tree.item(item)['tags']
            if tags:
                file_path = tags[0]
                self.open_file_or_folder(file_path)
    
    def show_context_menu(self, event):
        """显示右键菜单"""
        # 选中右键点击的项目
        item = self.file_tree.identify_row(event.y)
        if item:
            self.file_tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def open_selected_file(self):
        """打开选中的文件"""
        selection = self.file_tree.selection()
        if selection:
            item = selection[0]
            tags = self.file_tree.item(item)['tags']
            if tags:
                file_path = tags[0]
                self.open_file_or_folder(file_path)
    
    def open_selected_folder(self):
        """打开选中文件所在的文件夹"""
        selection = self.file_tree.selection()
        if selection:
            item = selection[0]
            tags = self.file_tree.item(item)['tags']
            if tags:
                file_path = tags[0]
                folder_path = os.path.dirname(file_path)
                self.open_file_or_folder(folder_path)
    
    def copy_selected_path(self):
        """复制选中文件的路径到剪贴板"""
        selection = self.file_tree.selection()
        if selection:
            item = selection[0]
            tags = self.file_tree.item(item)['tags']
            if tags:
                file_path = tags[0]
                self.root.clipboard_clear()
                self.root.clipboard_append(file_path)
                self.status_var.set(f"✓ 已复制路径: {os.path.basename(file_path)}")
    
    def remove_from_index(self):
        """从索引中移除选中的文件"""
        selection = self.file_tree.selection()
        if selection:
            item = selection[0]
            tags = self.file_tree.item(item)['tags']
            if tags:
                file_path = tags[0]
                if messagebox.askyesno("确认", f"确定要从索引中移除这个文件吗？\n{file_path}"):
                    try:
                        cursor = self.conn.cursor()
                        cursor.execute('DELETE FROM file_index WHERE file_path = ?', (file_path,))
                        self.conn.commit()
                        self.load_indexed_files()
                        self.add_chat_message("系统", f"已从索引中移除：{os.path.basename(file_path)}")
                    except Exception as e:
                        messagebox.showerror("错误", f"移除失败：{str(e)}")
    
    def send_question(self, event=None):
        """发送问题给AI机器人"""
        # 检查文件加载状态
        if not self.files_loaded and self.total_files > 0:
            progress_msg = f"文件索引加载中 {self.loading_progress}%，请稍候..."
            self.add_chat_message("系统", progress_msg)
            return
        
        # 保存用户原始输入
        user_input = self.question_entry.get().strip()
        
        # 获取选中的文件类型（不附加到问题中，而是作为过滤条件）
        # 注意：数据库中存储的file_type带点号（如'.dwg'），所以这里需要加上点号
        self.selected_file_types = [f'.{ext}' for ext, var in self.include_vars.items() if var.get()]
        
        question = user_input
        
        if not question:
            return
        
        # 处理快捷命令
        if self._handle_quick_commands(question):
            return
        
        # 检查是否是搜索命令，如果是则自动清屏
        question_lower = question.lower()
        search_keywords = ['搜索', '查找', '找', '寻找', '搜', '找到', '找一下', '找找']
        is_search = any(keyword in question_lower for keyword in search_keywords) or question.startswith('#')
        
        if is_search:
            # 自动清屏
            self.clear_chat()
        
        # 保存到历史记录（只保存用户输入，不包含自动附加的内容）
        self.save_to_history(user_input)
        
        self.question_entry.delete(0, tk.END)
        
        # 显示用户问题（如果有文件类型过滤，显示提示）
        if self.selected_file_types:
            # 显示时去掉点号，更友好
            display_types = [ft.lstrip('.') for ft in self.selected_file_types]
            display_question = f"{question} [文件类型: {'+'.join(display_types)}]"
        else:
            display_question = question
        
        self.add_chat_message("用户", display_question)
        
        # 清除所有排除过滤器复选框
        for var in self.exclude_vars.values():
            var.set(False)
        
        # 禁用发送按钮
        self.send_button.config(state='disabled')
        self.status_var.set("AI正在思考...")
        
        # 在后台线程中处理问题
        threading.Thread(target=self._process_question, args=(question,), daemon=True).start()
    
    def _handle_quick_commands(self, question):
        """处理快捷命令
        
        支持的命令：
        - cls 或 clear: 清屏
        - help 或 帮助: 显示帮助
        - 词库 或 ciku: 打开词库管理
        - 历史 或 lishi 或 history: 打开文件夹历史
        - key 或 apikey 或 api: 打开API KEY配置
        - 离线 或 offline 或 lx: 切换到离线模式
        - 在线 或 online 或 zx: 切换到在线模式
        - #空格 + 内容: 搜索文件
        
        返回 True 表示已处理命令，False 表示继续正常处理
        """
        cmd = question.lower().strip()
        
        # 筛选设置快捷命令
        if cmd in ['1', '2', '12']:
            if cmd == '1':
                self.show_files_var.set(True)
                self.show_folders_var.set(False)
                self.add_chat_message("系统", "✅ 筛选设置已更新：只显示文件")
                self.question_entry.delete(0, tk.END)
                return True
            elif cmd == '2':
                self.show_files_var.set(False)
                self.show_folders_var.set(True)
                self.add_chat_message("系统", "✅ 筛选设置已更新：只显示文件夹")
                self.question_entry.delete(0, tk.END)
                return True
            elif cmd == '12':
                self.show_files_var.set(True)
                self.show_folders_var.set(True)
                self.add_chat_message("系统", "✅ 筛选设置已更新：显示文件和文件夹")
                self.question_entry.delete(0, tk.END)
                return True
        
        # 主题切换快捷命令
        if cmd in ['亮', 'light', '默认']:
            self.theme_var.set("light")
            self.apply_theme()
            self.add_chat_message("系统", "🌞 已切换到默认主题")
            self.question_entry.delete(0, tk.END)
            return True
        
        if cmd in ['暗', 'dark', '暗黑']:
            self.theme_var.set("dark")
            self.apply_theme()
            self.add_chat_message("系统", "🌙 已切换到暗黑主题")
            self.question_entry.delete(0, tk.END)
            return True
        
        # 清屏命令
        if cmd in ['cls', 'clear']:
            self.question_entry.delete(0, tk.END)
            self.clear_chat()
            return True
        
        # 帮助命令（不需要#）
        if cmd in ['help', '帮助', 'h']:
            self.question_entry.delete(0, tk.END)
            help_text = """快捷命令帮助：

📌 基本命令：
• cls 或 clear - 清空聊天记录
• help 或 帮助 - 显示此帮助信息

🔍 搜索命令：
• # 关键词 - 快速搜索文件（例如：#报告）
• 搜索 关键词 - 标准搜索
• 搜索 关键词1 关键词2 - AND搜索（同时包含）
• 搜索 关键词1+关键词2 - OR搜索（包含任意一个）
• 搜索 关键词 -排除词 - 排除搜索（排除文件名）
• 搜索 关键词 -L 路径词 - 路径排除（排除路径中包含指定词的文件）

📝 搜索语法详解：
  AND关系：空格分隔，必须同时包含
    示例：搜索 报告 合同 → 同时包含"报告"和"合同"
  
  OR关系：+ 号连接，包含任意一个
    示例：搜索 报告+合同 → 包含"报告"或"合同"
  
  排除关键词：- 号标记（排除文件名和内容）
    示例：搜索 报告 -草稿 -备份 → 包含"报告"但文件名不包含"草稿"或"备份"
  
  路径排除：-L 参数（不区分大小写）
    示例：搜索 报告 -L 旧版 测试 → 包含"报告"但路径不包含"旧版"或"测试"
    说明：-L 后面的关键词只用于路径排除，- 后面的关键词只用于文件名排除
  
  混合使用：
    示例：搜索 2024 报告+合同 -草稿 -L 备份 旧版
    含义：搜索包含"2024"且包含"报告"或"合同"的文件，文件名不含"草稿"，路径不含"备份"或"旧版"

🎯 筛选设置：
• 1 - 只显示文件
• 2 - 只显示文件夹
• 12 - 显示文件和文件夹

🎨 主题切换：
• 亮 或 light 或 默认 - 切换到默认主题
• 暗 或 dark 或 暗黑 - 切换到暗黑主题

⚙️ 功能命令：
• 词库 或 ciku - 打开私有词库管理
• 历史 或 lishi 或 history - 打开文件夹历史
• key 或 apikey 或 api - 打开API KEY配置

🔄 模式切换：
• 离线 或 offline 或 lx - 切换到离线模式
• 在线 或 online 或 zx - 切换到在线模式

💡 提示：
• 使用快速排除复选框可以快速过滤文件类型
• 双击聊天记录区域可以选择复制内容
• F1 键可以切换文件管理区域显示/隐藏"""
            self.add_chat_message("系统", help_text)
            return True
        
        # 词库命令（不需要#）
        if cmd in ['词库', 'ciku']:
            self.question_entry.delete(0, tk.END)
            self.open_knowledge_manager()
            return True
        
        # 历史命令（不需要#）
        if cmd in ['历史', 'lishi', 'history']:
            self.question_entry.delete(0, tk.END)
            self.show_folder_history()
            return True
        
        # API KEY配置命令（不需要#）
        if cmd in ['key', 'apikey', 'api']:
            self.question_entry.delete(0, tk.END)
            self.open_api_config()
            return True
        
        # 工作模式切换命令
        if cmd in ['离线', 'offline', 'lx']:
            self.question_entry.delete(0, tk.END)
            self.work_mode_var.set("offline-离线模式")
            self.on_work_mode_change(event=True)
            return True
        
        if cmd in ['在线', 'online', 'zx', 'api模式']:
            self.question_entry.delete(0, tk.END)
            self.work_mode_var.set("api-在线模式")
            self.on_work_mode_change(event=True)
            return True
        
        # 搜索命令：# 开头（保留快速搜索功能）
        if question.startswith('#'):
            cmd_part = question[1:].strip()
            
            # #空格 + 内容 = 搜索
            if cmd_part:
                # 转换为搜索命令
                search_query = f"搜索 {cmd_part}"
                self.question_entry.delete(0, tk.END)
                self.question_entry.insert(0, search_query)
                # 继续处理搜索
                return False
        
        return False
    
    def _process_question(self, question):
        """处理用户问题（后台线程）"""
        try:
            # 检查工作模式
            if self.work_mode_var.get().startswith("offline"):
                # 离线模式：使用本地智能处理
                answer = self._process_offline(question)
            else:
                # 在线模式：使用API处理
                answer = self._process_online(question)
            
            # 保存对话记录
            cursor = self.conn.cursor()
            cursor.execute('INSERT INTO chat_history (question, answer) VALUES (?, ?)', 
                          (question, answer))
            self.conn.commit()
            
            # 更新界面
            self.root.after(0, lambda: self._update_after_answer(answer))
            
        except Exception as e:
            error_msg = f"处理问题时出错: {str(e)}"
            self.root.after(0, lambda: self._update_after_answer(error_msg))
    
    def _process_offline(self, question):
        """离线模式处理"""
        # 1. 优先检查私有词库（使用选择的匹配模式）
        offline_priv_mode = self.offline_priv_var.get().split('-')[0] if '-' in self.offline_priv_var.get() else self.offline_priv_var.get()
        private_result = self._search_private_knowledge_offline(question)
        if private_result:
            return private_result
        
        # 2. 然后检查是否有明确的功能指令
        offline_result = self._check_specific_functions(question)
        if offline_result:
            return offline_result
        
        # 3. 检查是否是文件搜索请求
        if self._is_file_search_request(question):
            file_result = self._search_local_files(question)
            if file_result:
                return file_result
        
        # 4. 使用离线引擎处理通用问题（传入匹配模式）
        offline_priv_mode = self.offline_priv_var.get().split('-')[0] if '-' in self.offline_priv_var.get() else self.offline_priv_var.get()
        general_result = self.offline_engine.process_question(question, offline_priv_mode)
        if general_result:
            return general_result
        
        return "抱歉，我无法理解您的问题。您可以尝试：\n• 数学计算：1+1、sqrt(16)\n• 时间查询：现在几点、今天星期几\n• 文件搜索：查找Python文件、搜索配置文件\n• 单位转换：1米等于多少厘米\n• 文本处理：\"hello\"转大写\n• 快递查询：查快递 圆通 YT1234567890\n• 天气查询：今天天气怎么样\n• 私有词库：添加自定义问答对\n• 或切换到在线模式获得更多功能"
    
    def _check_specific_functions(self, question):
        """检查特定功能请求"""
        question_lower = question.lower()
        
        # 数学计算关键词
        math_keywords = ['计算', '等于', '+', '-', '*', '/', 'sqrt', '^', '次方', '平方根']
        if any(keyword in question_lower for keyword in math_keywords):
            return self.offline_engine.handle_math(question_lower)
        
        # 时间查询关键词
        time_keywords = ['时间', '几点', '日期', '星期', '年份', '月份', '今天', '现在', '多少天']
        if any(keyword in question_lower for keyword in time_keywords):
            return self.offline_engine.handle_time(question_lower)
        
        # 单位转换关键词
        convert_keywords = ['转换', '等于多少', '厘米', '米', '千克', '克', '摄氏度', '华氏度']
        if any(keyword in question_lower for keyword in convert_keywords):
            return self.offline_engine.handle_conversion(question_lower)
        
        # 文本处理关键词
        text_keywords = ['大写', '小写', '字符数', '长度', '反转', '倒序']
        if any(keyword in question_lower for keyword in text_keywords):
            return self.offline_engine.handle_text_processing(question_lower, question)
        
        # 系统信息关键词
        system_keywords = ['系统', '电脑', '磁盘', '硬盘', '内存']
        if any(keyword in question_lower for keyword in system_keywords):
            return self.offline_engine.handle_system_info(question_lower)
        
        # 快递查询关键词
        express_keywords = ['快递', '物流', '包裹', '运单', '圆通', '顺丰', '申通', '中通', '韵达', 'yt', 'sf', 'sto', 'zto', 'yunda']
        if any(keyword in question_lower for keyword in express_keywords):
            return self._handle_express_query_online(question)
        
        # 天气查询关键词
        weather_keywords = ['天气', '温度', '下雨', '晴天', '阴天', '气温']
        if any(keyword in question_lower for keyword in weather_keywords):
            return self._handle_weather_query_online(question)
        
        return None
    
    def _handle_express_query(self, question):
        """处理快递查询"""
        # 提取可能的快递单号
        import re
        tracking_numbers = re.findall(r'[A-Z0-9]{10,20}', question.upper())
        
        result = "[快递查询] 离线模式无法查询实时快递信息。\n\n"
        
        if tracking_numbers:
            result += f"检测到快递单号：{', '.join(tracking_numbers)}\n\n"
        
        result += "建议操作：\n"
        result += "• 切换到在线模式使用天行API查询\n"
        result += "• 访问快递公司官网查询\n"
        result += "• 使用快递公司官方APP\n\n"
        
        result += "常用快递官网：\n"
        result += "• 圆通：www.yto.net.cn\n"
        result += "• 顺丰：www.sf-express.com\n"
        result += "• 申通：www.sto.cn\n"
        result += "• 中通：www.zto.com\n"
        result += "• 韵达：www.yunda.com"
        
        return result
    
    def _handle_weather_query(self, question):
        """处理天气查询"""
        result = "[天气查询] 离线模式无法获取实时天气信息。\n\n"
        result += "建议操作：\n"
        result += "• 切换到在线模式使用天行API查询\n"
        result += "• 查看手机天气应用\n"
        result += "• 访问天气网站：weather.com.cn\n"
        result += "• 使用语音助手询问天气"
        
        return result
    
    def _handle_express_query_online(self, question):
        """处理在线快递查询"""
        # 提取可能的快递单号
        import re
        tracking_numbers = re.findall(r'[A-Z0-9]{10,20}', question.upper())
        
        if not tracking_numbers:
            return "[快递查询] 请提供快递单号。\n示例：查快递 圆通 YT1234567890"
        
        result = "[快递查询] 天行机器人API不支持快递查询功能。\n\n"
        result += f"检测到快递单号：{', '.join(tracking_numbers)}\n\n"
        result += "建议使用专门的快递查询方式：\n"
        result += "• 访问快递公司官网查询\n"
        result += "• 使用快递公司官方APP\n"
        result += "• 微信小程序搜索对应快递公司\n\n"
        
        result += "常用快递官网：\n"
        result += "• 圆通：www.yto.net.cn\n"
        result += "• 顺丰：www.sf-express.com\n"
        result += "• 申通：www.sto.cn\n"
        result += "• 中通：www.zto.com\n"
        result += "• 韵达：www.yunda.com\n\n"
        
        result += "💡 如需集成快递查询API，建议使用：\n"
        result += "• 快递100 API (kuaidi100.com)\n"
        result += "• 快递鸟 API (kdniao.com)\n"
        result += "• 聚合数据快递API (juhe.cn)"
        
        return result
    
    def _handle_weather_query_online(self, question):
        """处理在线天气查询"""
        # 先尝试天行API，如果不行再提供建议
        try:
            # 调用天行API尝试天气查询
            api_result = self._call_tianapi(question)
            
            # 检查是否是有效的天气回答
            if api_result and not any(error in api_result.lower() for error in ['api调用失败', '网络请求失败', '格式错误']):
                return f"[天气查询] {api_result}"
            else:
                # API失败，提供备用建议
                result = "[天气查询] 天行API天气查询失败。\n\n"
                result += "建议使用其他方式查询天气：\n"
                result += "• 查看手机天气应用\n"
                result += "• 访问中国天气网：weather.com.cn\n"
                result += "• 使用语音助手询问天气\n"
                result += "• 微信小程序搜索\"天气\""
                return result
                
        except Exception as e:
            result = "[天气查询] 查询失败。\n\n"
            result += "建议使用其他方式查询天气：\n"
            result += "• 查看手机天气应用\n"
            result += "• 访问中国天气网：weather.com.cn\n"
            result += "• 使用语音助手询问天气"
            return result
    
    def _is_file_search_request(self, question):
        """判断是否是文件搜索请求"""
        question_lower = question.lower()
        
        # 文件搜索关键词
        search_keywords = [
            '查找', '搜索', '找', '文件', '文档', '图片', '视频', '音频',
            'python', 'java', 'txt', 'doc', 'pdf', 'jpg', 'png', 'mp4', 'mp3',
            '配置', '代码', '脚本', '数据', '报告', '表格'
        ]
        
        return any(keyword in question_lower for keyword in search_keywords)
    
    def _search_private_knowledge_offline(self, question):
        """离线模式下搜索私有词库"""
        cursor = self.conn.cursor()
        question_lower = question.lower().strip()
        
        # 使用离线模式的匹配设置
        priv_setting = self.offline_priv_var.get()
        if '-' in priv_setting:
            priv_mode = priv_setting.split('-')[0]
            mode_name = priv_setting.split('-')[1]
        else:
            priv_mode = priv_setting
            mode_name = "未知匹配"
        
        try:
            if priv_mode == "0":  # 完整匹配（也检查关键词）
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE LOWER(TRIM(question)) = ? OR LOWER(TRIM(keywords)) = ?
                    LIMIT 1
                ''', (question_lower, question_lower))
                
            elif priv_mode == "1":  # 智能匹配（使用关键词匹配）
                keywords = question_lower.split()
                if not keywords:
                    return None
                    
                conditions = []
                params = []
                for keyword in keywords:
                    conditions.append("(LOWER(question) LIKE ? OR LOWER(keywords) LIKE ?)")
                    params.extend([f'%{keyword}%', f'%{keyword}%'])
                
                if conditions:
                    query = f'''
                        SELECT answer, question FROM private_knowledge 
                        WHERE {' OR '.join(conditions)}
                        ORDER BY (
                            CASE WHEN LOWER(question) = ? THEN 3
                                 WHEN LOWER(question) LIKE ? THEN 2
                                 ELSE 1 END
                        ) DESC
                        LIMIT 1
                    '''
                    params.extend([question_lower, f'%{question_lower}%'])
                    cursor.execute(query, params)
                else:
                    return None
                    
            elif priv_mode == "2":  # 模糊匹配（也检查关键词）
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE LOWER(question) LIKE ? OR LOWER(keywords) LIKE ?
                    LIMIT 1
                ''', (f'%{question_lower}%', f'%{question_lower}%'))
                
            elif priv_mode == "3":  # 结尾匹配（也检查关键词）
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE ? LIKE '%' || LOWER(TRIM(question)) OR ? LIKE '%' || LOWER(TRIM(keywords))
                    LIMIT 1
                ''', (question_lower, question_lower))
                
            elif priv_mode == "4":  # 开头匹配（也检查关键词）
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE ? LIKE LOWER(TRIM(question)) || '%' OR ? LIKE LOWER(TRIM(keywords)) || '%'
                    LIMIT 1
                ''', (question_lower, question_lower))
            else:
                return None
            
            result = cursor.fetchone()
            if result:
                # 统一处理：result 可能是 (answer,) 或 (answer, question)
                answer = result[0]
                matched_question = result[1] if len(result) > 1 else None
                
                # 如果匹配的问题与原问题不完全相同，显示匹配信息
                if matched_question and matched_question.lower().strip() != question_lower:
                    return f"[本地词库-{mode_name}] 匹配到：「{matched_question}」\n\n{answer}"
                else:
                    return f"[本地词库-{mode_name}]\n{answer}"
            
        except Exception as e:
            print(f"Debug: 私有词库搜索错误: {e}")
            return None
        
        return None
    
    def _process_online(self, question):
        """在线模式处理"""
        # 1. 检查是否有明确的功能指令（快递、天气等）
        online_specific_result = self._check_online_specific_functions(question)
        if online_specific_result:
            return online_specific_result
        
        # 2. 检查是否是关于本地文件的问题
        local_answer = self._search_local_files(question)
        
        if local_answer:
            # 如果找到本地相关信息，结合AI回答
            enhanced_question = f"用户问：{question}\n\n我找到的相关本地文件信息：{local_answer}\n\n请基于这些信息给出有用的回答。"
        else:
            enhanced_question = question
        
        # 3. 调用天行API
        return self._call_tianapi(enhanced_question)
    
    def _check_online_specific_functions(self, question):
        """检查在线模式的特定功能请求"""
        question_lower = question.lower()
        
        # 快递查询关键词
        express_keywords = ['快递', '物流', '包裹', '运单', '圆通', '顺丰', '申通', '中通', '韵达', 'yt', 'sf', 'sto', 'zto', 'yunda']
        if any(keyword in question_lower for keyword in express_keywords):
            return self._handle_express_query_online(question)
        
        # 天气查询关键词
        weather_keywords = ['天气', '温度', '下雨', '晴天', '阴天', '气温']
        if any(keyword in question_lower for keyword in weather_keywords):
            return self._handle_weather_query_online(question)
        
        return None
    
    def _search_local_files(self, question):
        """搜索本地文件 - 优化版本
        
        搜索语法：
        - 空格分隔 = AND 关系（必须同时包含）：搜索 报告 合同
        - + 号连接 = OR 关系（包含任意一个）：搜索 报告+合同
        - 排除词用 - 号：搜索 报告 -草稿（排除文件名中包含"草稿"）
        - 路径排除用 -L：搜索 报告 -L 旧版 测试（排除路径中包含"旧版"或"测试"的文件）
        """
        cursor = self.conn.cursor()
        
        # 定义需要过滤的触发词（不参与实际搜索）
        trigger_words = [
            '搜索', '查找', '找', '寻找', '搜', '找到', '找一下', '找找',
            '文件', '文档', '图片', '视频', '音频', '资料', '数据',
            '帮我', '请', '一下', '有没有', '哪些', '什么', '的',
            'search', 'find'
        ]
        
        # 解析搜索关键词和排除词
        words = question.lower().split()
        include_groups = []  # AND 组：每组内是 OR 关系，组之间是 AND 关系
        exclude_keywords = []  # 文件名/内容排除关键词
        exclude_path_keywords = []  # 路径排除关键词（-L 后面的）
        
        # 标记是否进入排除模式
        in_exclude_mode = False
        in_path_exclude_mode = False  # 是否在 -L 后面
        
        for word in words:
            if word.startswith('-') and len(word) > 1:
                # 检查是否是 -L 或 -l 标志（不区分大小写）
                if word[1:].upper() == 'L':
                    in_path_exclude_mode = True
                    in_exclude_mode = False  # 退出普通排除模式
                    continue
                # 遇到-开头的词，进入排除模式，并添加该词（去掉-）
                in_exclude_mode = True
                in_path_exclude_mode = False
                exclude_keywords.append(word[1:])
            elif word == '-':
                # 单独的-，进入排除模式
                in_exclude_mode = True
                in_path_exclude_mode = False
            elif in_path_exclude_mode:
                # 在 -L 后面，所有词都是路径排除关键词
                exclude_path_keywords.append(word)
            elif in_exclude_mode:
                # 在普通排除模式下，检查是否是 L 标志（不区分大小写）
                if word.upper() == 'L':
                    in_path_exclude_mode = True
                    in_exclude_mode = False
                else:
                    # 所有词都是普通排除关键词
                    exclude_keywords.append(word)
            else:
                # 不在排除模式下，检查是否是触发词
                if word not in trigger_words:
                    # 检查是否包含 + 号（OR 关系）
                    if '+' in word:
                        # 分割 + 号，形成 OR 组
                        or_keywords = [kw.strip() for kw in word.split('+') if kw.strip()]
                        if or_keywords:
                            include_groups.append(or_keywords)
                    else:
                        # 单个关键词，作为独立的 AND 条件
                        include_groups.append([word])
        
        # 如果没有包含关键词，返回空
        if not include_groups:
            return None
        
        # 尝试使用全文搜索 (FTS5) 进行快速搜索
        file_results = self._fts_search(include_groups, exclude_keywords, exclude_path_keywords, self.selected_folders, self.selected_file_types)
        folder_results = self._fts_search_folders(include_groups, exclude_keywords, exclude_path_keywords, self.selected_folders)
        
        # 如果FTS搜索失败或结果不足，使用传统搜索
        if len(file_results) + len(folder_results) < 5:
            traditional_file_results = self._traditional_search(include_groups, exclude_keywords, exclude_path_keywords, self.selected_folders, self.selected_file_types)
            traditional_folder_results = self._traditional_search_folders(include_groups, exclude_keywords, exclude_path_keywords, self.selected_folders)
            
            # 合并结果，去重
            seen_paths = {result[1] for result in file_results}
            for result in traditional_file_results:
                if result[1] not in seen_paths:
                    file_results.append(result)
                    seen_paths.add(result[1])
            
            seen_folder_paths = {result[1] for result in folder_results}
            for result in traditional_folder_results:
                if result[1] not in seen_folder_paths:
                    folder_results.append(result)
                    seen_folder_paths.add(result[1])
        
        # 合并文件和文件夹结果，根据用户选择筛选
        all_results = []
        
        # 根据复选框状态添加结果
        if self.show_files_var.get():
            # 添加文件结果
            for result in file_results:
                all_results.append(('file',) + result)
        
        if self.show_folders_var.get():
            # 添加文件夹结果
            for result in folder_results:
                all_results.append(('folder',) + result)
        
        if all_results:
            # 生成唯一的结果ID并存储完整结果
            result_id = f"search_{hash(question)}_{len(all_results)}_{hash(str(all_results))}"
            self.hidden_results[result_id] = all_results
            
            # 显示前10个结果
            display_count = min(10, len(all_results))
            
            # 构建搜索提示信息
            search_parts = []
            for group in include_groups:
                if len(group) > 1:
                    search_parts.append(f"({' OR '.join(group)})")
                else:
                    search_parts.append(group[0])
            
            search_info = f"搜索: {' AND '.join(search_parts)}"
            if exclude_keywords:
                search_info += f" (排除: {', '.join(exclude_keywords)})"
            
            # 统计实际显示的结果
            displayed_files = len([r for r in all_results if r[0] == 'file'])
            displayed_folders = len([r for r in all_results if r[0] == 'folder'])
            
            # 构建结果描述
            result_desc_parts = []
            if self.show_files_var.get() and displayed_files > 0:
                result_desc_parts.append(f"{displayed_files} 个文件")
            if self.show_folders_var.get() and displayed_folders > 0:
                result_desc_parts.append(f"{displayed_folders} 个文件夹")
            
            if result_desc_parts:
                result_desc = "和".join(result_desc_parts)
            else:
                result_desc = "0 个项目"
            
            result_text = f"{search_info}\n找到 {result_desc}：\n\n"
            
            for i, result in enumerate(all_results[:display_count], 1):
                result_type = result[0]
                
                if result_type == 'file':
                    _, file_name, file_path, preview, file_type, file_size = result
                    
                    # 格式化文件大小
                    if file_size < 1024:
                        size_str = f"{file_size}B"
                    elif file_size < 1024*1024:
                        size_str = f"{file_size//1024}KB"
                    else:
                        size_str = f"{file_size//(1024*1024)}MB"
                    
                    result_text += f"{i}. 📄 {file_name} ({file_type}, {size_str})\n"
                    result_text += f"   📁 路径: {file_path}\n"
                    result_text += f"   🔗 完整路径: {file_path}\n"
                    
                    # 显示内容预览（如果有）
                    if preview and preview != f"[{file_type[1:].upper()}文件]":
                        preview_short = preview[:100].replace('\n', ' ').strip()
                        if len(preview) > 100:
                            preview_short += "..."
                        result_text += f"   📝 预览: {preview_short}\n"
                
                elif result_type == 'folder':
                    _, folder_name, folder_path, file_count, subfolder_count, total_size = result
                    
                    size_str = self._format_size(total_size)
                    result_text += f"{i}. 📁 {folder_name} (文件夹)\n"
                    result_text += f"   📂 路径: {folder_path}\n"
                    result_text += f"   🔗 完整路径: {folder_path}\n"
                    result_text += f"   📊 包含: {file_count}个文件, {subfolder_count}个子文件夹, {size_str}\n"
                
                result_text += "\n"
            
            # 如果有更多结果，添加扩展按钮
            if len(all_results) > display_count:
                remaining_count = len(all_results) - display_count
                result_text += f"🔽 还有 {remaining_count} 个项目未显示，点击展开更多 [ID:{result_id}]\n"
            
            return result_text.strip()
        elif not self.show_files_var.get() and not self.show_folders_var.get():
            # 用户没有选择任何显示类型
            return "请至少选择显示文件或文件夹中的一种类型。"
        else:
            # 有搜索结果但被筛选掉了
            total_files = len(file_results)
            total_folders = len(folder_results)
            if total_files > 0 or total_folders > 0:
                return f"找到了 {total_files} 个文件和 {total_folders} 个文件夹，但根据当前筛选设置未显示任何结果。请调整显示选项。"
        
        return None
    
    def _fts_search(self, include_groups, exclude_keywords, exclude_path_keywords, folder_paths=None, file_types=None):
        """使用全文搜索进行快速搜索
        
        Args:
            include_groups: 包含关键词组（AND关系）
            exclude_keywords: 文件名/内容排除关键词列表
            exclude_path_keywords: 路径排除关键词列表（-L 后面的）
            folder_paths: 限制搜索的文件夹路径列表（可选）
            file_types: 限制搜索的文件类型列表（可选）
        """
        cursor = self.conn.cursor()
        search_results = []
        
        try:
            # 构建FTS查询
            fts_terms = []
            for group in include_groups:
                if len(group) > 1:
                    # OR组：用括号包围，用OR连接
                    group_query = '(' + ' OR '.join([f'"{term}"' for term in group]) + ')'
                    fts_terms.append(group_query)
                else:
                    # 单个词
                    fts_terms.append(f'"{group[0]}"')
            
            # AND连接所有组
            fts_query = ' AND '.join(fts_terms)
            
            # 添加文件名/内容排除条件
            if exclude_keywords:
                for exclude_word in exclude_keywords:
                    fts_query += f' NOT "{exclude_word}"'
            
            # 构建SQL查询 - 添加文件夹和文件类型过滤
            where_conditions = ['file_fts MATCH ?']
            params = [fts_query]
            
            if folder_paths:
                folder_conditions = ' OR '.join(['fi.file_path LIKE ?' for _ in folder_paths])
                where_conditions.append(f'({folder_conditions})')
                params.extend([f'{path}%' for path in folder_paths])
            
            if file_types:
                type_conditions = ' OR '.join(['fi.file_type = ?' for _ in file_types])
                where_conditions.append(f'({type_conditions})')
                params.extend(file_types)
            
            where_clause = ' AND '.join(where_conditions)
            
            sql_query = f'''
                SELECT fi.file_name, fi.file_path, fi.content_preview, fi.file_type, fi.file_size,
                       rank, snippet(file_fts, 1, '<mark>', '</mark>', '...', 32) as snippet
                FROM file_fts 
                JOIN file_index fi ON file_fts.rowid = fi.id
                WHERE {where_clause}
                ORDER BY rank
                LIMIT 50
            '''
            
            cursor.execute(sql_query, params)
            
            results = cursor.fetchall()
            
            for row in results:
                file_name, file_path, content_preview, file_type, file_size, rank, snippet = row
                
                # 如果有路径排除关键词，检查路径
                if exclude_path_keywords:
                    should_exclude = False
                    file_path_lower = file_path.lower()
                    for exclude_word in exclude_path_keywords:
                        if exclude_word in file_path_lower:
                            should_exclude = True
                            break
                    if should_exclude:
                        continue  # 跳过这个结果
                
                # 使用snippet作为预览，如果没有则使用原始预览
                preview = snippet if snippet else content_preview
                search_results.append((file_name, file_path, preview, file_type, file_size))
            
            print(f"FTS搜索找到 {len(search_results)} 个结果")
            
        except Exception as e:
            print(f"FTS搜索失败: {e}")
            search_results = []
        
        return search_results
    
    def _traditional_search(self, include_groups, exclude_keywords, exclude_path_keywords, folder_paths=None, file_types=None):
        """传统搜索方法作为备用
        
        Args:
            include_groups: 包含关键词组（AND关系）
            exclude_keywords: 文件名/内容排除关键词列表
            exclude_path_keywords: 路径排除关键词列表（-L 后面的）
            folder_paths: 限制搜索的文件夹路径列表（可选）
            file_types: 限制搜索的文件类型列表（可选）
        """
        cursor = self.conn.cursor()
        
        # 构建SQL查询 - 添加文件夹和文件类型过滤
        where_conditions = []
        params = []
        
        if folder_paths:
            folder_conditions = ' OR '.join(['file_path LIKE ?' for _ in folder_paths])
            where_conditions.append(f'({folder_conditions})')
            params.extend([f'{path}%' for path in folder_paths])
        
        if file_types:
            type_conditions = ' OR '.join(['file_type = ?' for _ in file_types])
            where_conditions.append(f'({type_conditions})')
            params.extend(file_types)
        
        if where_conditions:
            where_clause = ' AND '.join(where_conditions)
            sql_query = f'SELECT file_name, file_path, content_preview, file_type, file_size FROM file_index WHERE {where_clause}'
            cursor.execute(sql_query, params)
        else:
            cursor.execute('SELECT file_name, file_path, content_preview, file_type, file_size FROM file_index')
        
        all_files = cursor.fetchall()
        
        search_results = []
        
        for file_name, file_path, preview, file_type, file_size in all_files:
            # 只在文件名和内容中搜索，不包含路径
            search_text = f"{file_name.lower()}"
            if preview:
                search_text += f" {preview.lower()}"
            
            # 检查是否匹配所有 AND 组
            match_all_groups = True
            for or_group in include_groups:
                # 检查是否匹配组内至少一个关键词（OR）
                match_any_in_group = False
                for keyword in or_group:
                    if keyword in search_text:
                        match_any_in_group = True
                        break
                
                if not match_any_in_group:
                    match_all_groups = False
                    break
            
            if match_all_groups:
                search_results.append((file_name, file_path, preview, file_type, file_size))
        
        # 过滤掉包含文件名/内容排除关键词的文件
        if exclude_keywords:
            filtered_results = []
            for file_name, file_path, preview, file_type, file_size in search_results:
                should_exclude = False
                
                # 只检查文件名和内容
                search_text = f"{file_name.lower()}"
                if preview:
                    search_text += f" {preview.lower()}"
                
                for exclude_word in exclude_keywords:
                    if exclude_word in search_text:
                        should_exclude = True
                        break
                
                if not should_exclude:
                    filtered_results.append((file_name, file_path, preview, file_type, file_size))
            
            search_results = filtered_results
        
        # 过滤掉路径中包含排除关键词的文件
        if exclude_path_keywords:
            filtered_results = []
            for file_name, file_path, preview, file_type, file_size in search_results:
                should_exclude = False
                file_path_lower = file_path.lower()
                
                for exclude_word in exclude_path_keywords:
                    if exclude_word in file_path_lower:
                        should_exclude = True
                        break
                
                if not should_exclude:
                    filtered_results.append((file_name, file_path, preview, file_type, file_size))
            
            search_results = filtered_results
        
        print(f"传统搜索找到 {len(search_results)} 个结果")
        return search_results
    
    def _fts_search_folders(self, include_groups, exclude_keywords, exclude_path_keywords, folder_paths=None):
        """使用全文搜索进行文件夹快速搜索
        
        Args:
            include_groups: 包含关键词组（AND关系）
            exclude_keywords: 文件名/内容排除关键词列表
            exclude_path_keywords: 路径排除关键词列表（-L 后面的）
            folder_paths: 限制搜索的文件夹路径列表（可选）
        """
        cursor = self.conn.cursor()
        search_results = []
        
        try:
            # 构建FTS查询
            fts_terms = []
            for group in include_groups:
                if len(group) > 1:
                    # OR组：用括号包围，用OR连接
                    group_query = '(' + ' OR '.join([f'"{term}"' for term in group]) + ')'
                    fts_terms.append(group_query)
                else:
                    # 单个词
                    fts_terms.append(f'"{group[0]}"')
            
            # AND连接所有组
            fts_query = ' AND '.join(fts_terms)
            
            # 添加文件名/内容排除条件
            if exclude_keywords:
                for exclude_word in exclude_keywords:
                    fts_query += f' NOT "{exclude_word}"'
            
            # 构建SQL查询 - 添加文件夹过滤
            if folder_paths:
                folder_conditions = ' OR '.join(['fi.folder_path LIKE ?' for _ in folder_paths])
                sql_query = f'''
                    SELECT fi.folder_name, fi.folder_path, fi.file_count, fi.subfolder_count, fi.total_size
                    FROM folder_fts 
                    JOIN folder_index fi ON folder_fts.rowid = fi.id
                    WHERE folder_fts MATCH ? AND ({folder_conditions})
                    ORDER BY fi.depth, fi.folder_name
                    LIMIT 20
                '''
                params = [fts_query] + [f'{path}%' for path in folder_paths]
                cursor.execute(sql_query, params)
            else:
                cursor.execute('''
                    SELECT fi.folder_name, fi.folder_path, fi.file_count, fi.subfolder_count, fi.total_size
                    FROM folder_fts 
                    JOIN folder_index fi ON folder_fts.rowid = fi.id
                    WHERE folder_fts MATCH ?
                    ORDER BY fi.depth, fi.folder_name
                    LIMIT 20
                ''', (fts_query,))
            
            results = cursor.fetchall()
            
            for row in results:
                folder_name, folder_path, file_count, subfolder_count, total_size = row
                
                # 如果有路径排除关键词，检查路径
                if exclude_path_keywords:
                    should_exclude = False
                    folder_path_lower = folder_path.lower()
                    for exclude_word in exclude_path_keywords:
                        if exclude_word in folder_path_lower:
                            should_exclude = True
                            break
                    if should_exclude:
                        continue  # 跳过这个结果
                
                search_results.append((folder_name, folder_path, file_count, subfolder_count, total_size))
            
            print(f"FTS文件夹搜索找到 {len(search_results)} 个结果")
            
        except Exception as e:
            print(f"FTS文件夹搜索失败: {e}")
            search_results = []
        
        return search_results
    
    def _traditional_search_folders(self, include_groups, exclude_keywords, exclude_path_keywords, folder_paths=None):
        """传统文件夹搜索方法作为备用
        
        Args:
            include_groups: 包含关键词组（AND关系）
            exclude_keywords: 文件名排除关键词列表
            exclude_path_keywords: 路径排除关键词列表（-L 后面的）
            folder_paths: 限制搜索的文件夹路径列表（可选）
        """
        cursor = self.conn.cursor()
        
        # 构建SQL查询 - 添加文件夹过滤
        if folder_paths:
            folder_conditions = ' OR '.join(['folder_path LIKE ?' for _ in folder_paths])
            sql_query = f'SELECT folder_name, folder_path, file_count, subfolder_count, total_size FROM folder_index WHERE ({folder_conditions})'
            params = [f'{path}%' for path in folder_paths]
            cursor.execute(sql_query, params)
        else:
            cursor.execute('SELECT folder_name, folder_path, file_count, subfolder_count, total_size FROM folder_index')
        
        all_folders = cursor.fetchall()
        
        search_results = []
        
        for folder_name, folder_path, file_count, subfolder_count, total_size in all_folders:
            # 只在文件夹名中搜索，不包含路径
            search_text = f"{folder_name.lower()}"
            
            # 检查是否匹配所有 AND 组
            match_all_groups = True
            for or_group in include_groups:
                # 检查是否匹配组内至少一个关键词（OR）
                match_any_in_group = False
                for keyword in or_group:
                    if keyword in search_text:
                        match_any_in_group = True
                        break
                
                if not match_any_in_group:
                    match_all_groups = False
                    break
            
            if match_all_groups:
                search_results.append((folder_name, folder_path, file_count, subfolder_count, total_size))
        
        # 过滤掉文件夹名中包含排除关键词的文件夹
        if exclude_keywords:
            filtered_results = []
            for folder_name, folder_path, file_count, subfolder_count, total_size in search_results:
                should_exclude = False
                
                # 只检查文件夹名
                search_text = f"{folder_name.lower()}"
                
                for exclude_word in exclude_keywords:
                    if exclude_word in search_text:
                        should_exclude = True
                        break
                
                if not should_exclude:
                    filtered_results.append((folder_name, folder_path, file_count, subfolder_count, total_size))
            
            search_results = filtered_results
        
        # 过滤掉路径中包含排除关键词的文件夹
        if exclude_path_keywords:
            filtered_results = []
            for folder_name, folder_path, file_count, subfolder_count, total_size in search_results:
                should_exclude = False
                folder_path_lower = folder_path.lower()
                
                for exclude_word in exclude_path_keywords:
                    if exclude_word in folder_path_lower:
                        should_exclude = True
                        break
                
                if not should_exclude:
                    filtered_results.append((folder_name, folder_path, file_count, subfolder_count, total_size))
            
            search_results = filtered_results
        
        print(f"传统文件夹搜索找到 {len(search_results)} 个结果")
        return search_results
    
    def _call_tianapi(self, question):
        """调用天行API"""
        try:
            params = {
                'key': self.api_key,
                'question': question,
                'mode': int(self.mode_var.get().split('-')[0]),  # 提取数字部分
                'restype': 0  # 文本类型
            }
            
            response = requests.get(self.api_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('code') == 200:
                result = data.get('result', {})
                reply = result.get('reply', '抱歉，我无法理解您的问题。')
                
                # 检查回答是否包含模板变量，如果有则提供更好的回答
                if '{' in reply and '}' in reply:
                    return "抱歉，API返回的回答格式有误。建议：\n• 尝试重新提问\n• 切换到离线模式\n• 检查网络连接"
                
                return reply
            else:
                return f"API调用失败: {data.get('msg', '未知错误')}"
                
        except requests.exceptions.RequestException as e:
            return f"网络请求失败: {str(e)}\n建议切换到离线模式继续使用。"
        except json.JSONDecodeError:
            return "API返回数据格式错误，建议切换到离线模式。"
        except Exception as e:
            return f"调用API时出错: {str(e)}\n建议切换到离线模式继续使用。"
    
    def _update_after_answer(self, answer):
        """收到回答后更新界面"""
        self.add_chat_message("AI助手", answer)
        self.send_button.config(state='normal')
        self.status_var.set("就绪")
    
    def add_chat_message(self, sender, message):
        """添加聊天消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.chat_display.insert(tk.END, f"[{timestamp}] {sender}:\n")
        
        # 处理消息内容，确保换行显示
        formatted_message = self._format_message_content(message)
        
        # 简化检测：只要包含路径格式就处理超链接
        if '📁 路径:' in formatted_message or '📂 路径:' in formatted_message:
            self._insert_message_with_links(formatted_message)
        else:
            self.chat_display.insert(tk.END, f"{formatted_message}\n\n")
        
        self.chat_display.see(tk.END)
    
    def _format_message_content(self, message):
        """格式化消息内容，路径行不换行"""
        if not message:
            return message
        
        # 处理长句子，在适当位置添加换行
        lines = message.split('\n')
        formatted_lines = []
        
        for line in lines:
            # 如果是路径行，不进行换行处理
            if '📁 路径:' in line:
                formatted_lines.append(line)
            elif len(line) <= 100:  # 短行直接保留
                formatted_lines.append(line)
            else:
                # 长行需要智能换行
                formatted_line = self._smart_wrap_line(line, 100)
                formatted_lines.append(formatted_line)
        
        return '\n'.join(formatted_lines)
    
    def _smart_wrap_line(self, line, max_width=80):
        """智能换行处理"""
        if len(line) <= max_width:
            return line
        
        # 优先在标点符号处换行
        punctuation = ['。', '！', '？', '；', '，', '.', '!', '?', ';', ',', ' ']
        
        result_lines = []
        current_line = ""
        words = []
        
        # 按标点符号分割
        temp_word = ""
        for char in line:
            temp_word += char
            if char in punctuation:
                words.append(temp_word)
                temp_word = ""
        
        if temp_word:  # 添加剩余部分
            words.append(temp_word)
        
        for word in words:
            # 如果添加这个词会超过长度限制
            if len(current_line + word) > max_width and current_line:
                result_lines.append(current_line.rstrip())
                current_line = word
            else:
                current_line += word
        
        if current_line:
            result_lines.append(current_line.rstrip())
        
        return '\n'.join(result_lines)
    
    def _insert_message_with_links(self, message):
        """插入包含超链接的消息"""
        # 先格式化消息内容
        formatted_message = self._format_message_content(message)
        lines = formatted_message.split('\n')
        
        for line in lines:
            if '📁 路径:' in line or '📂 路径:' in line:
                # 提取路径部分
                if '📁 路径:' in line:
                    parts = line.split('📁 路径: ')
                    path_type = 'file'
                else:
                    parts = line.split('📂 路径: ')
                    path_type = 'folder'
                
                if len(parts) == 2:
                    prefix = parts[0] + ('📁 路径: ' if path_type == 'file' else '📂 路径: ')
                    file_path = parts[1].strip()
                    
                    # 插入前缀
                    self.chat_display.insert(tk.END, prefix)
                    
                    # 插入相应的链接
                    if path_type == 'file':
                        self._insert_simple_link(file_path)
                    else:
                        self._insert_folder_link(file_path)
                    
                    self.chat_display.insert(tk.END, '\n')
                else:
                    self.chat_display.insert(tk.END, line + '\n')
            elif '🔗 完整路径:' in line:
                # 处理完整路径行，使用小字号
                parts = line.split('🔗 完整路径: ')
                if len(parts) == 2:
                    prefix = parts[0] + '🔗 完整路径: '
                    full_path = parts[1].strip()
                    
                    # 插入前缀
                    self.chat_display.insert(tk.END, prefix)
                    
                    # 插入完整路径，使用小字号
                    start_pos = self.chat_display.index(tk.INSERT)
                    self.chat_display.insert(tk.END, full_path)
                    end_pos = self.chat_display.index(tk.INSERT)
                    
                    # 设置小字号标签
                    self.chat_display.tag_add("small_text", start_pos, end_pos)
                    
                    self.chat_display.insert(tk.END, '\n')
                else:
                    self.chat_display.insert(tk.END, line + '\n')
            elif line.startswith('🔽 还有') and '点击展开更多' in line:
                # 处理扩展按钮
                start_pos = self.chat_display.index(tk.INSERT)
                
                # 提取结果ID（如果有）
                if '[ID:' in line:
                    button_text = line.split(' [ID:')[0]
                    result_id = line.split('[ID:')[1].rstrip(']')
                else:
                    button_text = line
                    result_id = f"expand_{hash(line)}"
                
                self.chat_display.insert(tk.END, button_text)
                end_pos = self.chat_display.index(tk.INSERT)
                
                # 添加扩展按钮标签
                self.chat_display.tag_add("expand_button", start_pos, end_pos)
                self.chat_display.tag_add(f"expand:{result_id}", start_pos, end_pos)
                
                self.chat_display.insert(tk.END, '\n')
            else:
                self.chat_display.insert(tk.END, line + '\n')
        
        self.chat_display.insert(tk.END, '\n')
    
    def _insert_simple_link(self, file_path):
        """插入简洁的文件链接"""
        # 显示简洁的链接文本
        link_text = "[打开文件]"
        
        start_pos = self.chat_display.index(tk.INSERT)
        self.chat_display.insert(tk.END, link_text)
        end_pos = self.chat_display.index(tk.INSERT)
        
        # 添加超链接标签
        self.chat_display.tag_add("hyperlink", start_pos, end_pos)
        unique_tag = f"path:{hash(file_path)}:{file_path}"
        self.chat_display.tag_add(unique_tag, start_pos, end_pos)
        
        # 为这个特定的链接添加悬浮事件（避免重复绑定）
        tooltip_tag = f"tooltip_{hash(file_path)}"
        self.chat_display.tag_add(tooltip_tag, start_pos, end_pos)
        
        # 只在第一次遇到这个 tag 时绑定事件
        if tooltip_tag not in self.bound_tooltip_tags:
            self.chat_display.tag_bind(tooltip_tag, "<Enter>", lambda e, p=file_path: self._show_tooltip(e, p))
            self.chat_display.tag_bind(tooltip_tag, "<Leave>", lambda e: self._hide_tooltip())
            self.chat_display.tag_bind(tooltip_tag, "<Motion>", lambda e: self._update_tooltip_position(e))
            self.bound_tooltip_tags.add(tooltip_tag)
        
        # 添加分隔符
        self.chat_display.insert(tk.END, " ")
        
        # 添加打开文件夹链接（打开文件所在的文件夹）
        folder_link_text = "[打开文件夹]"
        folder_start_pos = self.chat_display.index(tk.INSERT)
        self.chat_display.insert(tk.END, folder_link_text)
        folder_end_pos = self.chat_display.index(tk.INSERT)
        
        # 获取文件所在的文件夹路径
        parent_folder = os.path.dirname(file_path)
        
        # 添加文件夹超链接标签
        self.chat_display.tag_add("hyperlink", folder_start_pos, folder_end_pos)
        folder_unique_tag = f"folder:{hash(parent_folder)}:{parent_folder}"
        self.chat_display.tag_add(folder_unique_tag, folder_start_pos, folder_end_pos)
        
        # 为文件夹链接添加悬浮事件（避免重复绑定）
        folder_tooltip_tag = f"folder_tooltip_{hash(parent_folder)}"
        self.chat_display.tag_add(folder_tooltip_tag, folder_start_pos, folder_end_pos)
        
        # 只在第一次遇到这个 tag 时绑定事件
        if folder_tooltip_tag not in self.bound_tooltip_tags:
            self.chat_display.tag_bind(folder_tooltip_tag, "<Enter>", lambda e, p=parent_folder: self._show_folder_tooltip(e, p))
            self.chat_display.tag_bind(folder_tooltip_tag, "<Leave>", lambda e: self._hide_tooltip())
            self.chat_display.tag_bind(folder_tooltip_tag, "<Motion>", lambda e: self._update_tooltip_position(e))
            self.bound_tooltip_tags.add(folder_tooltip_tag)
        
        # 添加分隔符
        self.chat_display.insert(tk.END, " ")
        
        # 添加复制链接
        copy_link_text = "[复制]"
        copy_start_pos = self.chat_display.index(tk.INSERT)
        self.chat_display.insert(tk.END, copy_link_text)
        copy_end_pos = self.chat_display.index(tk.INSERT)
        
        # 添加复制超链接标签
        self.chat_display.tag_add("hyperlink", copy_start_pos, copy_end_pos)
        copy_unique_tag = f"copy:{hash(file_path)}:{file_path}"
        self.chat_display.tag_add(copy_unique_tag, copy_start_pos, copy_end_pos)
        
        # 为复制链接添加悬浮事件（避免重复绑定）
        copy_tooltip_tag = f"copy_tooltip_{hash(file_path)}"
        self.chat_display.tag_add(copy_tooltip_tag, copy_start_pos, copy_end_pos)
        
        # 只在第一次遇到这个 tag 时绑定事件
        if copy_tooltip_tag not in self.bound_tooltip_tags:
            self.chat_display.tag_bind(copy_tooltip_tag, "<Enter>", lambda e, p=file_path: self._show_copy_tooltip(e, p))
            self.chat_display.tag_bind(copy_tooltip_tag, "<Leave>", lambda e: self._hide_tooltip())
            self.chat_display.tag_bind(copy_tooltip_tag, "<Motion>", lambda e: self._update_tooltip_position(e))
            self.bound_tooltip_tags.add(copy_tooltip_tag)
        
        # 在链接后显示简化的路径信息
        file_name = os.path.basename(file_path)
        self.chat_display.insert(tk.END, f" ({file_name})")
    
    def _insert_folder_link(self, folder_path):
        """插入文件夹链接"""
        # 显示文件夹链接文本
        link_text = "[打开文件夹]"
        
        start_pos = self.chat_display.index(tk.INSERT)
        self.chat_display.insert(tk.END, link_text)
        end_pos = self.chat_display.index(tk.INSERT)
        
        # 添加超链接标签
        self.chat_display.tag_add("hyperlink", start_pos, end_pos)
        unique_tag = f"folder:{hash(folder_path)}:{folder_path}"
        self.chat_display.tag_add(unique_tag, start_pos, end_pos)
        
        # 为这个特定的链接添加悬浮事件（避免重复绑定）
        tooltip_tag = f"folder_tooltip_{hash(folder_path)}"
        self.chat_display.tag_add(tooltip_tag, start_pos, end_pos)
        
        # 只在第一次遇到这个 tag 时绑定事件
        if tooltip_tag not in self.bound_tooltip_tags:
            self.chat_display.tag_bind(tooltip_tag, "<Enter>", lambda e, p=folder_path: self._show_folder_tooltip(e, p))
            self.chat_display.tag_bind(tooltip_tag, "<Leave>", lambda e: self._hide_tooltip())
            self.chat_display.tag_bind(tooltip_tag, "<Motion>", lambda e: self._update_tooltip_position(e))
            self.bound_tooltip_tags.add(tooltip_tag)
        
        # 添加分隔符
        self.chat_display.insert(tk.END, " ")
        
        # 添加复制链接
        copy_link_text = "[复制]"
        copy_start_pos = self.chat_display.index(tk.INSERT)
        self.chat_display.insert(tk.END, copy_link_text)
        copy_end_pos = self.chat_display.index(tk.INSERT)
        
        # 添加复制超链接标签
        self.chat_display.tag_add("hyperlink", copy_start_pos, copy_end_pos)
        copy_unique_tag = f"copy:{hash(folder_path)}:{folder_path}"
        self.chat_display.tag_add(copy_unique_tag, copy_start_pos, copy_end_pos)
        
        # 为复制链接添加悬浮事件（避免重复绑定）
        copy_tooltip_tag = f"copy_tooltip_{hash(folder_path)}"
        self.chat_display.tag_add(copy_tooltip_tag, copy_start_pos, copy_end_pos)
        
        # 只在第一次遇到这个 tag 时绑定事件
        if copy_tooltip_tag not in self.bound_tooltip_tags:
            self.chat_display.tag_bind(copy_tooltip_tag, "<Enter>", lambda e, p=folder_path: self._show_copy_tooltip(e, p))
            self.chat_display.tag_bind(copy_tooltip_tag, "<Leave>", lambda e: self._hide_tooltip())
            self.chat_display.tag_bind(copy_tooltip_tag, "<Motion>", lambda e: self._update_tooltip_position(e))
            self.bound_tooltip_tags.add(copy_tooltip_tag)
        
        # 在链接后显示文件夹名称
        folder_name = os.path.basename(folder_path)
        self.chat_display.insert(tk.END, f" ({folder_name})")
    
    def _show_folder_tooltip(self, event, folder_path):
        """显示文件夹工具提示"""
        # 隐藏旧的 tooltip
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None
        
        # 创建新的 tooltip（使用单一窗口，避免焦点抢占）
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_attributes("-topmost", True)  # 保持在最上层
        self.tooltip.wm_geometry(f"+{event.x_root + 10}+{event.y_root + 10}")
        
        # 创建提示内容
        tooltip_frame = tk.Frame(self.tooltip, background="lightblue", relief="solid", borderwidth=1)
        tooltip_frame.pack()
        
        # 显示文件夹路径
        path_label = tk.Label(tooltip_frame, text=f"文件夹路径:\n{folder_path}", 
                             background="lightblue", justify="left", 
                             font=("Arial", 9), wraplength=400)
        path_label.pack(padx=5, pady=3)
        
        # 显示文件夹信息
        try:
            if os.path.exists(folder_path):
                # 统计文件夹中的文件数量
                file_count = 0
                for root, dirs, files in os.walk(folder_path):
                    file_count += len(files)
                    break  # 只统计当前目录，不递归
                
                info_label = tk.Label(tooltip_frame, 
                                    text=f"包含文件: {file_count}个",
                                    background="lightblue", justify="left", 
                                    font=("Arial", 8), foreground="darkblue")
                info_label.pack(padx=5, pady=(0, 3))
        except Exception:
            pass  # 如果获取文件夹信息失败，就不显示
    
    def _show_tooltip(self, event, file_path):
        """显示工具提示"""
        # 隐藏旧的 tooltip
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None
        
        # 创建新的 tooltip（使用单一窗口，避免焦点抢占）
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_attributes("-topmost", True)  # 保持在最上层
        self.tooltip.wm_geometry(f"+{event.x_root + 10}+{event.y_root + 10}")
        
        # 创建提示内容
        tooltip_frame = tk.Frame(self.tooltip, background="lightyellow", relief="solid", borderwidth=1)
        tooltip_frame.pack()
        
        # 显示完整路径
        path_label = tk.Label(tooltip_frame, text=f"完整路径:\n{file_path}", 
                             background="lightyellow", justify="left", 
                             font=("Arial", 9), wraplength=400)
        path_label.pack(padx=5, pady=3)
        
        # 显示文件信息
        try:
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M:%S")
                size_str = self._format_size(file_size)
                
                info_label = tk.Label(tooltip_frame, 
                                    text=f"大小: {size_str}\n修改时间: {file_time}",
                                    background="lightyellow", justify="left", 
                                    font=("Arial", 8), foreground="gray")
                info_label.pack(padx=5, pady=(0, 3))
        except Exception:
            pass  # 如果获取文件信息失败，就不显示
    
    def _hide_tooltip(self):
        """隐藏工具提示"""
        if hasattr(self, 'tooltip') and self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None
    
    def _update_tooltip_position(self, event):
        """更新工具提示位置"""
        if hasattr(self, 'tooltip') and self.tooltip:
            self.tooltip.wm_geometry(f"+{event.x_root + 10}+{event.y_root + 10}")
    
    def _show_copy_tooltip(self, event, path):
        """显示复制工具提示"""
        # 隐藏旧的 tooltip
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None
        
        # 创建新的 tooltip（使用单一窗口，避免焦点抢占）
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_attributes("-topmost", True)  # 保持在最上层
        self.tooltip.wm_geometry(f"+{event.x_root + 10}+{event.y_root + 10}")
        
        # 创建提示内容
        tooltip_frame = tk.Frame(self.tooltip, background="lightgreen", relief="solid", borderwidth=1)
        tooltip_frame.pack()
        
        # 显示复制提示
        copy_label = tk.Label(tooltip_frame, text="点击复制路径", 
                             background="lightgreen", justify="left", 
                             font=("Arial", 9))
        copy_label.pack(padx=5, pady=3)
    
    def _copy_path_to_clipboard(self, path):
        """复制文件到剪贴板（使用 Windows API 快速复制）"""
        # 在后台线程中执行复制操作
        def copy_task():
            try:
                import platform
                
                # 规范化路径
                abs_path = os.path.abspath(path)
                
                if not os.path.exists(abs_path):
                    self.root.after(0, lambda p=path: self.status_var.set(f"✗ 文件不存在: {p}"))
                    return
                
                system = platform.system()
                
                if system == "Windows":
                    # Windows: 使用 win32clipboard 直接操作剪贴板（快速）
                    try:
                        import win32clipboard
                        import win32con
                        
                        # 打开剪贴板
                        win32clipboard.OpenClipboard()
                        win32clipboard.EmptyClipboard()
                        
                        # 准备文件路径（需要以双 null 结尾）
                        file_path = abs_path + '\0\0'
                        
                        # 使用 CF_HDROP 格式（Windows 文件拖放格式）
                        # 构建 DROPFILES 结构
                        import struct
                        # DROPFILES 结构：20 字节头部
                        # pFiles (4 bytes): 文件列表偏移量
                        # pt.x (4 bytes): 鼠标 X 位置
                        # pt.y (4 bytes): 鼠标 Y 位置
                        # fNC (4 bytes): 是否在非客户区
                        # fWide (4 bytes): 是否使用 Unicode
                        offset = 20
                        dropfiles = struct.pack('IiiII', offset, 0, 0, 0, 1)  # fWide=1 表示 Unicode
                        
                        # 将路径转换为 Unicode 并添加到数据中
                        file_data = dropfiles + file_path.encode('utf-16le')
                        
                        # 设置剪贴板数据
                        win32clipboard.SetClipboardData(win32con.CF_HDROP, file_data)
                        win32clipboard.CloseClipboard()
                        
                        file_type = "文件" if os.path.isfile(abs_path) else "文件夹"
                        basename = os.path.basename(path)
                        self.root.after(0, lambda ft=file_type, bn=basename: self.status_var.set(f"✓ 已复制{ft}: {bn}"))
                    
                    except ImportError:
                        # 如果没有安装 pywin32，回退到 PowerShell 方式
                        import subprocess
                        escaped_path = abs_path.replace("'", "''")
                        ps_cmd = f'powershell -Command "Set-Clipboard -Path \'{escaped_path}\'"'
                        subprocess.run(ps_cmd, shell=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
                        file_type = "文件" if os.path.isfile(abs_path) else "文件夹"
                        basename = os.path.basename(path)
                        self.root.after(0, lambda ft=file_type, bn=basename: self.status_var.set(f"✓ 已复制{ft}: {bn}"))
                
                elif system == "Darwin":
                    # macOS: 使用 osascript
                    import subprocess
                    basename = os.path.basename(path)
                    if os.path.isfile(abs_path):
                        cmd = f'osascript -e \'set the clipboard to (read (POSIX file "{abs_path}") as «class furl»)\''
                        subprocess.run(cmd, shell=True, check=True)
                        self.root.after(0, lambda bn=basename: self.status_var.set(f"✓ 已复制文件: {bn}"))
                    elif os.path.isdir(abs_path):
                        cmd = f'osascript -e \'set the clipboard to POSIX file "{abs_path}"\''
                        subprocess.run(cmd, shell=True, check=True)
                        self.root.after(0, lambda bn=basename: self.status_var.set(f"✓ 已复制文件夹: {bn}"))
                
                elif system == "Linux":
                    # Linux: 使用 xclip 或 xsel
                    import subprocess
                    basename = os.path.basename(path)
                    if os.path.isfile(abs_path):
                        try:
                            subprocess.run(f'xclip -selection clipboard -t text/uri-list <<< "file://{abs_path}"', 
                                         shell=True, check=True)
                            self.root.after(0, lambda bn=basename: self.status_var.set(f"✓ 已复制文件: {bn}"))
                        except:
                            subprocess.run(f'echo "file://{abs_path}" | xsel --clipboard --input', 
                                         shell=True, check=True)
                            self.root.after(0, lambda bn=basename: self.status_var.set(f"✓ 已复制文件: {bn}"))
                    elif os.path.isdir(abs_path):
                        subprocess.run(f'echo "file://{abs_path}" | xclip -selection clipboard', 
                                     shell=True, check=True)
                        self.root.after(0, lambda bn=basename: self.status_var.set(f"✓ 已复制文件夹: {bn}"))
            
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda msg=error_msg: self.status_var.set(f"✗ 复制失败: {msg}"))
        
        # 启动后台线程
        import threading
        thread = threading.Thread(target=copy_task, daemon=True)
        thread.start()
    
    def on_link_click(self, event):
        """处理超链接点击事件"""
        # 获取点击位置的标签
        index = self.chat_display.index(f"@{event.x},{event.y}")
        tags = self.chat_display.tag_names(index)
        
        # 查找路径标签
        for tag in tags:
            if tag.startswith("copy:") and ":" in tag[5:]:
                # 复制链接格式: copy:hash:actual_path
                parts = tag.split(":", 2)
                if len(parts) >= 3:
                    path = parts[2]
                    self._copy_path_to_clipboard(path)
                    break
            elif tag.startswith("folder:") and ":" in tag[7:]:
                # 文件夹链接格式: folder:hash:actual_path
                parts = tag.split(":", 2)
                if len(parts) >= 3:
                    folder_path = parts[2]
                    # 对于文件夹链接，直接打开文件夹路径
                    self.open_file_or_folder(folder_path)
                    break
            elif tag.startswith("path:") and ":" in tag[5:]:
                # 文件链接格式: path:hash:actual_path
                parts = tag.split(":", 2)
                if len(parts) >= 3:
                    file_path = parts[2]
                    # 检查这是文件链接还是文件夹链接（来自文件的"打开文件夹"）
                    if os.path.isfile(file_path):
                        # 如果是文件，打开文件
                        self.open_file_or_folder(file_path)
                    else:
                        # 如果是文件夹，打开文件夹
                        self.open_file_or_folder(file_path)
                    break
            elif tag.startswith("path:"):
                # 旧格式兼容: path:actual_path
                file_path = tag[5:]
                self.open_file_or_folder(file_path)
                break
    
    def on_expand_click(self, event):
        """处理扩展按钮点击事件"""
        # 获取点击位置的标签
        index = self.chat_display.index(f"@{event.x},{event.y}")
        tags = self.chat_display.tag_names(index)
        
        # 查找扩展标签
        for tag in tags:
            if tag.startswith("expand:"):
                result_id = tag[7:]  # 移除 "expand:" 前缀
                self.show_expanded_results(result_id)
                break
    
    def show_expanded_results(self, result_id):
        """显示扩展的搜索结果"""
        if result_id in self.hidden_results:
            all_results = self.hidden_results[result_id]
            
            # 根据当前筛选设置过滤结果
            filtered_results = []
            for result in all_results:
                if len(result) > 0:
                    result_type = result[0]
                    if result_type == 'file' and self.show_files_var.get():
                        filtered_results.append(result)
                    elif result_type == 'folder' and self.show_folders_var.get():
                        filtered_results.append(result)
                else:
                    # 兼容旧格式（没有类型标识的文件结果）
                    if self.show_files_var.get():
                        filtered_results.append(('file',) + result)
            
            # 显示第11个开始的结果
            if len(filtered_results) > 10:
                remaining_count = len(filtered_results) - 10
                result_text = f"显示剩余的 {remaining_count} 个项目：\n\n"
                
                for i, result in enumerate(filtered_results[10:], 11):
                    result_type = result[0] if len(result) > 5 else 'file'
                    
                    if result_type == 'file':
                        if len(result) == 6:  # 新格式
                            _, file_name, file_path, preview, file_type, file_size = result
                        else:  # 兼容旧格式
                            file_name, file_path, preview, file_type, file_size = result
                        
                        # 格式化文件大小
                        if file_size < 1024:
                            size_str = f"{file_size}B"
                        elif file_size < 1024*1024:
                            size_str = f"{file_size//1024}KB"
                        else:
                            size_str = f"{file_size//(1024*1024)}MB"
                        
                        result_text += f"{i}. 📄 {file_name} ({file_type}, {size_str})\n"
                        result_text += f"   📁 路径: {file_path}\n"
                        result_text += f"   🔗 完整路径: {file_path}\n"
                        
                        # 显示内容预览（如果有）
                        if preview and preview != f"[{file_type[1:].upper()}文件]":
                            preview_short = preview[:100].replace('\n', ' ').strip()
                            if len(preview) > 100:
                                preview_short += "..."
                            result_text += f"   📝 预览: {preview_short}\n"
                    
                    elif result_type == 'folder':
                        _, folder_name, folder_path, file_count, subfolder_count, total_size = result
                        
                        size_str = self._format_size(total_size)
                        result_text += f"{i}. 📁 {folder_name} (文件夹)\n"
                        result_text += f"   📂 路径: {folder_path}\n"
                        result_text += f"   🔗 完整路径: {folder_path}\n"
                        result_text += f"   📊 包含: {file_count}个文件, {subfolder_count}个子文件夹, {size_str}\n"
                    
                    result_text += "\n"
                
                # 直接调用超链接处理方法
                timestamp = datetime.now().strftime("%H:%M:%S")
                self.chat_display.insert(tk.END, f"[{timestamp}] 系统:\n")
                self._insert_message_with_links(result_text.strip())
                self.chat_display.see(tk.END)
                
                # 清理已使用的缓存
                del self.hidden_results[result_id]
    
    def clear_chat(self):
        """清屏功能"""
        self.chat_display.delete(1.0, tk.END)
        
        # 清空隐藏结果缓存
        self.hidden_results.clear()
        
        # 清空已绑定的 tooltip tag 记录
        self.bound_tooltip_tags.clear()
        
        # 添加欢迎消息
        self.add_chat_message("系统", "聊天记录已清空。你好！我是你的本地资料管理助手。")
    
    def clear_input(self, event=None):
        """清空输入框"""
        self.question_entry.delete(0, tk.END)
        return "break"  # 阻止事件继续传播
    
    def open_file_or_folder(self, path):
        """打开文件或文件夹（非阻塞方式）"""
        def open_in_background():
            try:
                import subprocess
                import platform
                
                if not os.path.exists(path):
                    self.root.after(0, lambda: messagebox.showerror("错误", f"文件不存在：{path}"))
                    self.root.after(0, lambda: self.status_var.set(f"✗ 文件不存在"))
                    return
                
                system = platform.system()
                basename = os.path.basename(path)
                item_type = "文件" if os.path.isfile(path) else "文件夹"
                
                if system == "Windows":
                    if os.path.isfile(path):
                        # 打开文件（非阻塞）
                        subprocess.Popen(['cmd', '/c', 'start', '', path], shell=True)
                    else:
                        # 打开文件夹（非阻塞）
                        subprocess.Popen(['explorer', path])
                elif system == "Darwin":  # macOS
                    subprocess.Popen(['open', path])
                else:  # Linux
                    subprocess.Popen(['xdg-open', path])
                    
                self.root.after(0, lambda t=item_type, n=basename: self.status_var.set(f"✓ 已打开{t}: {n}"))
                
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda: messagebox.showerror("错误", f"无法打开文件：{error_msg}"))
                self.root.after(0, lambda msg=error_msg: self.status_var.set(f"✗ 打开失败: {msg}"))
        
        # 在后台线程中执行打开操作，避免阻塞主线程
        import threading
        thread = threading.Thread(target=open_in_background, daemon=True)
        thread.start()
    
    def __del__(self):
        """析构函数，关闭数据库连接"""
        if hasattr(self, 'conn'):
            self.conn.close()

class KnowledgeManager:
    """私有词库管理窗口"""
    def __init__(self, parent, conn):
        self.conn = conn
        self.parent = parent  # LocalFileManager 实例
        
        self.window = tk.Toplevel(parent.root)  # 使用 parent.root 作为父窗口
        self.window.title("私有词库管理")
        # 初始大小，实际大小由center_window设置
        self.window.geometry("800x900")
        self.window.transient(parent.root)
        self.window.grab_set()
        
        # 居中显示窗口
        self.center_window()
        
        self.create_widgets()
        self.load_knowledge()
        
        # 应用当前主题
        self.apply_theme()
        
        # 绑定 ESC 键到整个窗口及所有子控件（在所有控件创建后）
        self._bind_escape_key(self.window)
        
        # 特别处理 Text 控件，让 ESC 键不被拦截
        self.question_entry.bind('<Escape>', lambda e: self.window.destroy())
        self.answer_entry.bind('<Escape>', lambda e: self.window.destroy())
        
        # 不在这里设置关闭事件，由父类处理
    
    def _bind_escape_key(self, widget):
        """递归绑定 ESC 键到窗口及所有子控件"""
        # 绑定时返回 "break" 来阻止事件继续传播
        widget.bind('<Escape>', lambda e: self._close_window())
        for child in widget.winfo_children():
            self._bind_escape_key(child)
    
    def _close_window(self):
        """关闭窗口"""
        self.window.destroy()
        return "break"  # 阻止事件继续传播
    
    def apply_theme(self):
        """应用主题到词库管理窗口"""
        # 获取父窗口的主题设置
        if hasattr(self.parent, 'theme_var'):
            theme = self.parent.theme_var.get()
        else:
            theme = "light"
        
        if theme == "dark":
            # 暗黑主题配色
            bg_color = "#2b2b2b"
            fg_color = "#e0e0e0"
            text_bg = "#1e1e1e"
            text_fg = "#ffffff"
            entry_bg = "#3c3c3c"
            entry_fg = "#ffffff"
            select_bg = "#4a4a4a"
            select_fg = "#ffffff"
            button_bg = "#3c3c3c"
            button_fg = "#e0e0e0"
            
            # 尝试设置 Windows 暗黑标题栏（仅 Windows 10/11）
            try:
                import ctypes
                hwnd = ctypes.windll.user32.GetParent(self.window.winfo_id())
                # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, 20, ctypes.byref(ctypes.c_int(1)), ctypes.sizeof(ctypes.c_int)
                )
            except:
                pass
            
            # 设置窗口背景
            self.window.configure(bg=bg_color)
            
            # 配置 ttk 样式
            style = ttk.Style()
            style.theme_use('clam')
            
            style.configure(".", background=bg_color, foreground=fg_color)
            style.configure("TFrame", background=bg_color)
            style.configure("TLabel", background=bg_color, foreground=fg_color)
            style.configure("TLabelframe", background=bg_color, foreground=fg_color)
            style.configure("TLabelframe.Label", background=bg_color, foreground=fg_color)
            
            style.configure("TButton", background=button_bg, foreground=button_fg,
                          borderwidth=1, focuscolor=select_bg)
            style.map("TButton",
                     background=[('active', select_bg), ('pressed', '#555555')],
                     foreground=[('active', fg_color)])
            
            style.configure("TEntry", fieldbackground=entry_bg, foreground=entry_fg,
                          insertcolor=entry_fg, borderwidth=1)
            
            style.configure("Treeview", background=entry_bg, foreground=fg_color,
                          fieldbackground=entry_bg, borderwidth=1)
            style.configure("Treeview.Heading", background=button_bg, foreground=fg_color,
                          borderwidth=1)
            style.map("Treeview",
                     background=[('selected', select_bg)],
                     foreground=[('selected', fg_color)])
            
            style.configure("Vertical.TScrollbar",
                          background=button_bg,
                          troughcolor=bg_color,
                          bordercolor=bg_color,
                          arrowcolor=fg_color,
                          darkcolor=button_bg,
                          lightcolor=button_bg)
            style.map("Vertical.TScrollbar",
                     background=[('active', select_bg), ('pressed', '#555555')])
            
            # 设置 Text 控件（问题和答案输入框）
            self.question_entry.configure(bg=text_bg, fg=text_fg, insertbackground=text_fg,
                                         selectbackground=select_bg, selectforeground=select_fg)
            self.answer_entry.configure(bg=text_bg, fg=text_fg, insertbackground=text_fg,
                                       selectbackground=select_bg, selectforeground=select_fg)
            
            # ttk.Entry 控件的样式已通过上面的 style.configure("TEntry") 设置
        else:
            # 浅色主题
            bg_color = "SystemButtonFace"
            fg_color = "SystemButtonText"
            text_bg = "#ffffff"
            text_fg = "#000000"
            entry_bg = "#ffffff"
            entry_fg = "#000000"
            
            # 恢复 Windows 浅色标题栏
            try:
                import ctypes
                hwnd = ctypes.windll.user32.GetParent(self.window.winfo_id())
                # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, 20, ctypes.byref(ctypes.c_int(0)), ctypes.sizeof(ctypes.c_int)
                )
            except:
                pass
            
            # 设置窗口背景
            self.window.configure(bg=bg_color)
            
            # 恢复默认主题
            style = ttk.Style()
            try:
                style.theme_use('vista')
            except:
                try:
                    style.theme_use('winnative')
                except:
                    style.theme_use('default')
            
            # 设置 Text 控件
            self.question_entry.configure(bg=text_bg, fg=text_fg, insertbackground=text_fg)
            self.answer_entry.configure(bg=text_bg, fg=text_fg, insertbackground=text_fg)
            
            # ttk.Entry 控件的样式已通过默认主题设置
    
    def center_window(self):
        """让窗口在屏幕中央显示"""
        self.window.update_idletasks()
        
        # 获取窗口尺寸
        window_width = 800
        
        # 获取屏幕尺寸
        screen_width = self.window.winfo_screenwidth()
        screen_height = self.window.winfo_screenheight()
        
        # 高度设置为屏幕高度（留出任务栏空间）
        window_height = screen_height - 80
        
        # 计算居中位置
        x = (screen_width - window_width) // 2
        y = 0
        
        # 设置窗口位置
        self.window.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    def create_widgets(self):
        """创建词库管理界面"""
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加新词条区域
        add_frame = ttk.LabelFrame(main_frame, text="添加新词条", padding="10")
        add_frame.pack(fill=tk.X, pady=(0, 15))
        
        # 问题输入
        ttk.Label(add_frame, text="问题:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.question_entry = tk.Text(add_frame, height=4, width=50, wrap=tk.WORD)
        self.question_entry.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 添加问题输入框的滚动条
        question_scrollbar = ttk.Scrollbar(add_frame, orient=tk.VERTICAL, command=self.question_entry.yview)
        question_scrollbar.grid(row=1, column=2, sticky=(tk.N, tk.S), pady=(0, 10))
        self.question_entry.configure(yscrollcommand=question_scrollbar.set)
        
        # 答案输入
        ttk.Label(add_frame, text="答案:").grid(row=2, column=0, sticky=tk.W, pady=(0, 5))
        self.answer_entry = tk.Text(add_frame, height=6, width=50, wrap=tk.WORD)
        self.answer_entry.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 添加答案输入框的滚动条
        answer_scrollbar = ttk.Scrollbar(add_frame, orient=tk.VERTICAL, command=self.answer_entry.yview)
        answer_scrollbar.grid(row=3, column=2, sticky=(tk.N, tk.S), pady=(0, 10))
        self.answer_entry.configure(yscrollcommand=answer_scrollbar.set)
        
        # 关键词输入
        ttk.Label(add_frame, text="关键词(用空格分隔):").grid(row=4, column=0, sticky=tk.W, pady=(0, 5))
        self.keywords_entry = ttk.Entry(add_frame, width=50)
        self.keywords_entry.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 添加按钮
        ttk.Button(add_frame, text="添加词条", command=self.add_knowledge).grid(row=5, column=1, padx=(10, 0))
        
        add_frame.columnconfigure(0, weight=1)
        
        # 词条列表区域
        list_frame = ttk.LabelFrame(main_frame, text="现有词条", padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 搜索框
        search_frame = ttk.Frame(list_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT)
        self.search_entry = ttk.Entry(search_frame, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=(5, 10))
        self.search_entry.bind('<KeyRelease>', self.on_search)
        
        ttk.Button(search_frame, text="清空", command=self.clear_search).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(search_frame, text="全选", command=self.select_all).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(search_frame, text="取消全选", command=self.deselect_all).pack(side=tk.LEFT)
        
        # 创建Treeview
        columns = ('question', 'answer', 'keywords', 'created_time')
        self.knowledge_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=8)
        
        self.knowledge_tree.heading('question', text='问题')
        self.knowledge_tree.heading('answer', text='答案')
        self.knowledge_tree.heading('keywords', text='关键词')
        self.knowledge_tree.heading('created_time', text='创建时间')
        
        self.knowledge_tree.column('question', width=200)
        self.knowledge_tree.column('answer', width=300)
        self.knowledge_tree.column('keywords', width=150)
        self.knowledge_tree.column('created_time', width=120)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.knowledge_tree.yview)
        self.knowledge_tree.configure(yscrollcommand=scrollbar.set)
        
        self.knowledge_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 操作按钮
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        # 左侧按钮组 - 词条操作
        left_btn_frame = ttk.Frame(btn_frame)
        left_btn_frame.pack(side=tk.LEFT)
        
        ttk.Button(left_btn_frame, text="删除选中", command=self.delete_knowledge).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(left_btn_frame, text="编辑选中", command=self.edit_knowledge).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(left_btn_frame, text="查看详情", command=self.view_details).pack(side=tk.LEFT, padx=(0, 15))
        
        # 中间按钮组 - 导入导出
        middle_btn_frame = ttk.Frame(btn_frame)
        middle_btn_frame.pack(side=tk.LEFT)
        
        ttk.Button(middle_btn_frame, text="导入CSV", command=self.import_csv).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(middle_btn_frame, text="导出CSV", command=self.export_csv).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(middle_btn_frame, text="刷新列表", command=self.load_knowledge).pack(side=tk.LEFT, padx=(0, 15))
        
        # 右侧按钮
        ttk.Button(btn_frame, text="关闭", command=self.window.destroy).pack(side=tk.RIGHT)
    
    def add_knowledge(self):
        """添加新词条"""
        question = self.question_entry.get("1.0", tk.END).strip()
        answer = self.answer_entry.get("1.0", tk.END).strip()
        keywords = self.keywords_entry.get().strip()
        
        if not question or not answer:
            messagebox.showwarning("警告", "问题和答案不能为空！")
            return
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO private_knowledge (question, answer, keywords)
                VALUES (?, ?, ?)
            ''', (question, answer, keywords))
            self.conn.commit()
            
            # 清空输入框
            self.question_entry.delete("1.0", tk.END)
            self.answer_entry.delete("1.0", tk.END)
            self.keywords_entry.delete(0, tk.END)
            
            # 刷新列表
            self.load_knowledge()
            
            messagebox.showinfo("成功", "词条添加成功！")
            
        except Exception as e:
            messagebox.showerror("错误", f"添加词条失败: {str(e)}")
    
    def load_knowledge(self):
        """加载词条列表"""
        # 清空现有项目
        for item in self.knowledge_tree.get_children():
            self.knowledge_tree.delete(item)
        
        cursor = self.conn.cursor()
        cursor.execute('SELECT id, question, answer, keywords, created_time FROM private_knowledge ORDER BY created_time DESC')
        
        for row in cursor.fetchall():
            id_, question, answer, keywords, created_time = row
            
            # 截断长文本
            question_short = question[:50] + "..." if len(question) > 50 else question
            answer_short = answer[:80] + "..." if len(answer) > 80 else answer
            time_short = created_time[:16] if created_time else ""
            
            self.knowledge_tree.insert('', 'end', values=(question_short, answer_short, keywords, time_short), tags=(id_,))
    
    def delete_knowledge(self):
        """删除选中的词条"""
        selection = self.knowledge_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要删除的词条！")
            return
        
        # 显示将要删除的词条信息
        count = len(selection)
        if count == 1:
            # 单个删除时显示详细信息
            item = selection[0]
            values = self.knowledge_tree.item(item)['values']
            question = values[0]
            confirm_msg = f"确定要删除以下词条吗？\n\n问题：{question}"
        else:
            # 批量删除时显示数量
            confirm_msg = f"确定要删除选中的 {count} 个词条吗？"
        
        if messagebox.askyesno("确认删除", confirm_msg):
            try:
                cursor = self.conn.cursor()
                deleted_count = 0
                
                for item in selection:
                    item_id = self.knowledge_tree.item(item)['tags'][0]
                    cursor.execute('DELETE FROM private_knowledge WHERE id = ?', (item_id,))
                    deleted_count += 1
                
                self.conn.commit()
                self.load_knowledge()
                
                if deleted_count == 1:
                    messagebox.showinfo("成功", "词条删除成功！")
                else:
                    messagebox.showinfo("成功", f"成功删除 {deleted_count} 个词条！")
                
            except Exception as e:
                messagebox.showerror("错误", f"删除词条失败: {str(e)}")
    
    def edit_knowledge(self):
        """编辑选中的词条"""
        selection = self.knowledge_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要编辑的词条！")
            return
        
        if len(selection) > 1:
            messagebox.showwarning("警告", "一次只能编辑一个词条！")
            return
        
        item_id = self.knowledge_tree.item(selection[0])['tags'][0]
        
        # 获取完整数据
        cursor = self.conn.cursor()
        cursor.execute('SELECT question, answer, keywords FROM private_knowledge WHERE id = ?', (item_id,))
        row = cursor.fetchone()
        
        if row:
            question, answer, keywords = row
            
            # 填充到输入框
            self.question_entry.delete("1.0", tk.END)
            self.question_entry.insert("1.0", question)
            
            self.answer_entry.delete("1.0", tk.END)
            self.answer_entry.insert("1.0", answer)
            
            self.keywords_entry.delete(0, tk.END)
            self.keywords_entry.insert(0, keywords or "")
            
            # 删除原词条
            cursor.execute('DELETE FROM private_knowledge WHERE id = ?', (item_id,))
            self.conn.commit()
            self.load_knowledge()
            
            messagebox.showinfo("提示", "词条已加载到编辑区域，修改后点击'添加词条'保存。")
    
    def import_knowledge(self):
        """导入私有词库"""
        from tkinter import filedialog
        import json
        import csv
        
        file_path = filedialog.askopenfilename(
            title="选择要导入的词库文件",
            filetypes=[
                ("CSV文件", "*.csv"),
                ("JSON文件", "*.json"),
                ("文本文件", "*.txt"),
                ("所有文件", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            imported_count = 0
            skipped_count = 0
            cursor = self.conn.cursor()
            
            if file_path.endswith('.csv'):
                # CSV格式导入 - 支持多种编码
                encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
                csv_data = None
                
                for encoding in encodings:
                    try:
                        with open(file_path, 'r', encoding=encoding) as f:
                            # 检测CSV分隔符
                            sample = f.read(1024)
                            f.seek(0)
                            
                            # 尝试不同的分隔符
                            delimiter = ','
                            if sample.count(';') > sample.count(','):
                                delimiter = ';'
                            elif sample.count('\t') > sample.count(','):
                                delimiter = '\t'
                            
                            reader = csv.DictReader(f, delimiter=delimiter)
                            csv_data = list(reader)
                            break
                    except UnicodeDecodeError:
                        continue
                
                if csv_data is None:
                    raise Exception("无法读取CSV文件，请检查文件编码")
                
                # 检查CSV格式
                if not csv_data:
                    raise Exception("CSV文件为空")
                
                # 检查必需的列
                first_row = csv_data[0]
                required_columns = []
                
                # 支持多种列名格式
                question_cols = ['question', '问题', 'q', 'Q', 'Question']
                answer_cols = ['answer', '答案', 'a', 'A', 'Answer']
                keyword_cols = ['keywords', '关键词', 'keyword', 'tags', '标签']
                
                question_col = None
                answer_col = None
                keyword_col = None
                
                for col in first_row.keys():
                    if col in question_cols:
                        question_col = col
                    elif col in answer_cols:
                        answer_col = col
                    elif col in keyword_cols:
                        keyword_col = col
                
                if not question_col or not answer_col:
                    available_cols = list(first_row.keys())
                    raise Exception(f"CSV文件缺少必需的列。\n需要包含问题列和答案列。\n可用列: {available_cols}\n支持的问题列名: {question_cols}\n支持的答案列名: {answer_cols}")
                
                # 导入数据
                for row in csv_data:
                    question = str(row.get(question_col, '')).strip()
                    answer = str(row.get(answer_col, '')).strip()
                    keywords = str(row.get(keyword_col, '')).strip() if keyword_col else ''
                    
                    if question and answer:
                        # 检查是否已存在相同问题
                        cursor.execute('SELECT id FROM private_knowledge WHERE question = ?', (question,))
                        if cursor.fetchone():
                            skipped_count += 1
                            continue
                        
                        cursor.execute('''
                            INSERT INTO private_knowledge (question, answer, keywords)
                            VALUES (?, ?, ?)
                        ''', (question, answer, keywords))
                        imported_count += 1
                    else:
                        skipped_count += 1
                        
            elif file_path.endswith('.json'):
                # JSON格式导入
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and 'question' in item and 'answer' in item:
                            question = str(item['question']).strip()
                            answer = str(item['answer']).strip()
                            keywords = str(item.get('keywords', '')).strip()
                            
                            if question and answer:
                                # 检查是否已存在相同问题
                                cursor.execute('SELECT id FROM private_knowledge WHERE question = ?', (question,))
                                if cursor.fetchone():
                                    skipped_count += 1
                                    continue
                                
                                cursor.execute('''
                                    INSERT INTO private_knowledge (question, answer, keywords)
                                    VALUES (?, ?, ?)
                                ''', (question, answer, keywords))
                                imported_count += 1
                            else:
                                skipped_count += 1
                                
            elif file_path.endswith('.txt'):
                # 文本格式导入
                encodings = ['utf-8', 'gbk', 'gb2312']
                content = None
                
                for encoding in encodings:
                    try:
                        with open(file_path, 'r', encoding=encoding) as f:
                            content = f.read().strip()
                        break
                    except UnicodeDecodeError:
                        continue
                
                if content is None:
                    raise Exception("无法读取文本文件，请检查文件编码")
                
                # 解析文本：支持多种格式
                lines = content.split('\n')
                current_question = ""
                current_answer = ""
                
                for line in lines:
                    line = line.strip()
                    if line.startswith(('Q:', '问:', 'Question:', '问题:')):
                        current_question = line.split(':', 1)[1].strip()
                    elif line.startswith(('A:', '答:', 'Answer:', '答案:')):
                        current_answer = line.split(':', 1)[1].strip()
                        
                        if current_question and current_answer:
                            # 检查是否已存在相同问题
                            cursor.execute('SELECT id FROM private_knowledge WHERE question = ?', (current_question,))
                            if cursor.fetchone():
                                skipped_count += 1
                            else:
                                cursor.execute('''
                                    INSERT INTO private_knowledge (question, answer, keywords)
                                    VALUES (?, ?, ?)
                                ''', (current_question, current_answer, ''))
                                imported_count += 1
                            
                            current_question = ""
                            current_answer = ""
            
            self.conn.commit()
            self.load_knowledge()
            
            result_msg = f"导入完成！\n成功导入: {imported_count} 条\n跳过重复: {skipped_count} 条"
            messagebox.showinfo("导入结果", result_msg)
            
        except Exception as e:
            messagebox.showerror("导入错误", f"导入失败: {str(e)}\n\n提示：\n• CSV文件应包含'question'和'answer'列\n• 支持UTF-8、GBK等编码\n• 支持逗号、分号、制表符分隔")
    
    def on_search(self, event=None):
        """搜索词条"""
        search_text = self.search_entry.get().strip().lower()
        if not search_text:
            self.load_knowledge()
            return
        
        # 清空现有项目
        for item in self.knowledge_tree.get_children():
            self.knowledge_tree.delete(item)
        
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT id, question, answer, keywords, created_time 
            FROM private_knowledge 
            WHERE LOWER(question) LIKE ? OR LOWER(answer) LIKE ? OR LOWER(keywords) LIKE ?
            ORDER BY created_time DESC
        ''', (f'%{search_text}%', f'%{search_text}%', f'%{search_text}%'))
        
        for row in cursor.fetchall():
            id_, question, answer, keywords, created_time = row
            
            # 截断长文本
            question_short = question[:50] + "..." if len(question) > 50 else question
            answer_short = answer[:80] + "..." if len(answer) > 80 else answer
            time_short = created_time[:16] if created_time else ""
            
            self.knowledge_tree.insert('', 'end', values=(question_short, answer_short, keywords, time_short), tags=(id_,))
    
    def clear_search(self):
        """清空搜索"""
        self.search_entry.delete(0, tk.END)
        self.load_knowledge()
    
    def select_all(self):
        """全选所有词条"""
        for item in self.knowledge_tree.get_children():
            self.knowledge_tree.selection_add(item)
    
    def deselect_all(self):
        """取消全选"""
        self.knowledge_tree.selection_remove(self.knowledge_tree.selection())
    
    def import_csv(self):
        """导入CSV格式词库"""
        from tkinter import filedialog
        import csv
        
        file_path = filedialog.askopenfilename(
            title="选择CSV词库文件",
            filetypes=[("CSV文件", "*.csv")]
        )
        
        if not file_path:
            return
        
        try:
            imported_count = 0
            skipped_count = 0
            cursor = self.conn.cursor()
            
            # CSV格式导入 - 支持多种编码，优先使用utf-8-sig处理BOM
            encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312']
            csv_data = None
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        # 检测CSV分隔符
                        sample = f.read(1024)
                        f.seek(0)
                        
                        # 尝试不同的分隔符
                        delimiter = ','
                        if sample.count(';') > sample.count(','):
                            delimiter = ';'
                        elif sample.count('\t') > sample.count(','):
                            delimiter = '\t'
                        
                        reader = csv.DictReader(f, delimiter=delimiter)
                        csv_data = list(reader)
                        break
                except UnicodeDecodeError:
                    continue
            
            if csv_data is None:
                raise Exception("无法读取CSV文件，请检查文件编码")
            
            # 检查CSV格式
            if not csv_data:
                raise Exception("CSV文件为空")
            
            # 检查必需的列 - 清理列名中的BOM和空格
            first_row = csv_data[0]
            
            # 清理列名：移除BOM标记和首尾空格
            cleaned_cols = {}
            for col in first_row.keys():
                # 移除BOM标记 \ufeff 和空格
                cleaned_col = col.replace('\ufeff', '').strip()
                cleaned_cols[cleaned_col] = col  # 保存原始列名和清理后的映射
            
            # 支持多种列名格式
            question_cols = ['question', '问题', 'q', 'Q', 'Question']
            answer_cols = ['answer', '答案', 'a', 'A', 'Answer']
            keyword_cols = ['keywords', '关键词', 'keyword', 'tags', '标签']
            
            question_col = None
            answer_col = None
            keyword_col = None
            
            # 使用清理后的列名进行匹配
            for cleaned_col, original_col in cleaned_cols.items():
                if cleaned_col in question_cols:
                    question_col = original_col  # 使用原始列名访问数据
                elif cleaned_col in answer_cols:
                    answer_col = original_col
                elif cleaned_col in keyword_cols:
                    keyword_col = original_col
            
            if not question_col or not answer_col:
                available_cols = list(cleaned_cols.keys())
                raise Exception(f"CSV文件缺少必需的列。\n需要包含问题列和答案列。\n可用列: {available_cols}\n支持的问题列名: {question_cols}\n支持的答案列名: {answer_cols}")
            
            # 导入数据
            for row in csv_data:
                question = str(row.get(question_col, '')).strip()
                answer = str(row.get(answer_col, '')).strip()
                keywords = str(row.get(keyword_col, '')).strip() if keyword_col else ''
                
                if question and answer:
                    # 检查是否已存在相同问题
                    cursor.execute('SELECT id FROM private_knowledge WHERE question = ?', (question,))
                    if cursor.fetchone():
                        skipped_count += 1
                        continue
                    
                    cursor.execute('''
                        INSERT INTO private_knowledge (question, answer, keywords)
                        VALUES (?, ?, ?)
                    ''', (question, answer, keywords))
                    imported_count += 1
                else:
                    skipped_count += 1
            
            self.conn.commit()
            self.load_knowledge()
            
            result_msg = f"CSV导入完成！\n成功导入: {imported_count} 条\n跳过重复: {skipped_count} 条"
            messagebox.showinfo("导入结果", result_msg)
            
        except Exception as e:
            messagebox.showerror("导入错误", f"CSV导入失败: {str(e)}\n\n提示：\n• CSV文件应包含'question'和'answer'列\n• 支持UTF-8、GBK等编码\n• 支持逗号、分号、制表符分隔")
    
    def export_csv(self):
        """导出CSV格式词库"""
        from tkinter import filedialog
        import csv
        
        file_path = filedialog.asksaveasfilename(
            title="保存CSV词库文件",
            defaultextension=".csv",
            filetypes=[("CSV文件", "*.csv")]
        )
        
        if not file_path:
            return
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT question, answer, keywords FROM private_knowledge ORDER BY created_time')
            data = cursor.fetchall()
            
            if not data:
                messagebox.showwarning("警告", "没有词库数据可导出！")
                return
            
            # CSV格式导出 - 使用UTF-8 BOM编码，确保Excel正确识别中文
            # 只导出question, answer, keywords三列，方便重新导入
            with open(file_path, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['question', 'answer', 'keywords'])
                for row in data:
                    writer.writerow(row)
            
            messagebox.showinfo("成功", f"成功导出 {len(data)} 条词库记录到：\n{file_path}\n\n提示：导出的CSV文件可直接重新导入")
            
        except Exception as e:
            messagebox.showerror("错误", f"CSV导出失败: {str(e)}")
    
    def view_details(self):
        """查看选中词条的详细信息"""
        selection = self.knowledge_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要查看的词条！")
            return
        
        if len(selection) > 1:
            messagebox.showwarning("警告", "一次只能查看一个词条的详情！")
            return
        
        item_id = self.knowledge_tree.item(selection[0])['tags'][0]
        
        # 获取完整数据
        cursor = self.conn.cursor()
        cursor.execute('SELECT question, answer, keywords, created_time FROM private_knowledge WHERE id = ?', (item_id,))
        row = cursor.fetchone()
        
        if row:
            question, answer, keywords, created_time = row
            
            # 创建详情窗口
            detail_window = tk.Toplevel(self.window)
            detail_window.title("词条详情")
            detail_window.geometry("600x500")
            detail_window.transient(self.window)
            detail_window.grab_set()
            
            # 居中显示
            detail_window.update_idletasks()
            x = (detail_window.winfo_screenwidth() - 600) // 2
            y = (detail_window.winfo_screenheight() - 500) // 2
            detail_window.geometry(f"600x500+{x}+{y}")
            
            main_frame = ttk.Frame(detail_window, padding="15")
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # 问题
            ttk.Label(main_frame, text="问题:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
            question_text = tk.Text(main_frame, height=4, wrap=tk.WORD, state=tk.DISABLED)
            question_text.pack(fill=tk.X, pady=(0, 15))
            question_text.config(state=tk.NORMAL)
            question_text.insert("1.0", question)
            question_text.config(state=tk.DISABLED)
            
            # 答案
            ttk.Label(main_frame, text="答案:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
            answer_text = tk.Text(main_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
            answer_text.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
            answer_text.config(state=tk.NORMAL)
            answer_text.insert("1.0", answer)
            answer_text.config(state=tk.DISABLED)
            
            # 关键词和创建时间
            info_frame = ttk.Frame(main_frame)
            info_frame.pack(fill=tk.X, pady=(0, 15))
            
            ttk.Label(info_frame, text="关键词:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky=tk.W)
            ttk.Label(info_frame, text=keywords or "无").grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
            
            ttk.Label(info_frame, text="创建时间:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
            ttk.Label(info_frame, text=created_time or "未知").grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=(5, 0))
            
            # 关闭按钮
            ttk.Button(main_frame, text="关闭", command=detail_window.destroy).pack(pady=(10, 0))
    
    def export_knowledge(self):
        """导出私有词库"""
        from tkinter import filedialog
        import json
        import csv
        
        file_path = filedialog.asksaveasfilename(
            title="保存词库文件",
            defaultextension=".json",
            filetypes=[
                ("JSON文件", "*.json"),
                ("CSV文件", "*.csv"),
                ("文本文件", "*.txt")
            ]
        )
        
        if not file_path:
            return
        
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT question, answer, keywords, created_time FROM private_knowledge ORDER BY created_time')
            data = cursor.fetchall()
            
            if not data:
                messagebox.showwarning("警告", "没有词库数据可导出！")
                return
            
            if file_path.endswith('.json'):
                # JSON格式导出
                export_data = []
                for question, answer, keywords, created_time in data:
                    export_data.append({
                        'question': question,
                        'answer': answer,
                        'keywords': keywords or '',
                        'created_time': created_time
                    })
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, ensure_ascii=False, indent=2)
                    
            elif file_path.endswith('.csv'):
                # CSV格式导出
                with open(file_path, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['question', 'answer', 'keywords', 'created_time'])
                    for row in data:
                        writer.writerow(row)
                        
            elif file_path.endswith('.txt'):
                # 文本格式导出
                with open(file_path, 'w', encoding='utf-8') as f:
                    for question, answer, keywords, created_time in data:
                        f.write(f"Q: {question}\n")
                        f.write(f"A: {answer}\n")
                        if keywords:
                            f.write(f"关键词: {keywords}\n")
                        f.write(f"创建时间: {created_time}\n")
                        f.write("\n" + "="*50 + "\n\n")
            
            messagebox.showinfo("成功", f"成功导出 {len(data)} 条词库记录到：\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")

def main():
    root = tk.Tk()
    app = LocalFileManager(root)
    
    # 设置窗口关闭事件
    def on_closing():
        if hasattr(app, 'conn'):
            app.conn.close()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()