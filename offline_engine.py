#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
离线智能处理引擎
实现本地AI助手的各种功能
"""

import re
import math
import os
from datetime import datetime, timedelta
import calendar

class OfflineEngine:
    def __init__(self, db_conn=None):
        self.db_conn = db_conn
        self.init_knowledge_base()
    
    def init_knowledge_base(self):
        """初始化知识库"""
        self.general_qa = {
            "你好": "你好！我是你的本地助手，有什么可以帮助你的吗？",
            "谢谢": "不客气！很高兴能帮助到你。",
            "再见": "再见！有需要随时找我。",
            "帮助": "我可以帮你：计算数学题、查询时间、转换单位、搜索文件、处理文本等。",
            "功能": "我的功能包括：数学计算、时间查询、单位转换、文件管理、文本处理、系统信息查询等。",
            "python": "Python是一种高级编程语言，以其简洁的语法和强大的功能而闻名。",
            "编程": "编程是创建计算机程序的过程，涉及设计算法、编写代码和调试。",
            "人工智能": "人工智能(AI)是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。"
        }
    
    def handle_math(self, question):
        """处理数学计算
        
        支持的函数：
        - 基本运算：+, -, *, /, %, **（幂运算）
        - 括号：()
        - 平方根：sqrt(x)
        - 三角函数：sin(x), cos(x), tan(x)（x为弧度）
        - 反三角函数：asin(x), acos(x), atan(x)
        - 对数：log(x)（自然对数）, log10(x)（常用对数）
        - 指数：exp(x)（e^x）
        - 绝对值：abs(x)
        - 向上取整：ceil(x)
        - 向下取整：floor(x)
        - 幂运算：pow(x, y) 或 x**y
        - 常数：pi, e
        """
        try:
            # 替换中文数学符号
            question = question.replace('加', '+').replace('减', '-').replace('乘', '*').replace('除', '/')
            question = question.replace('×', '*').replace('÷', '/').replace('等于', '=')
            
            # 检查是否包含数学函数
            has_math_func = any(func in question.lower() for func in [
                'sqrt', 'sin', 'cos', 'tan', 'asin', 'acos', 'atan',
                'log', 'exp', 'abs', 'ceil', 'floor', 'pow', 'pi', 'e'
            ])
            
            if has_math_func:
                # 提取数学表达式（包含函数名）
                expr_match = re.search(r'[计算算]?\s*[:：]?\s*([\w\d+\-*/().%\s]+)', question)
                if expr_match:
                    safe_expr = expr_match.group(1).strip()
                else:
                    safe_expr = question
                
                # 创建安全的数学函数环境
                safe_dict = {
                    "sqrt": math.sqrt,
                    "sin": math.sin,
                    "cos": math.cos,
                    "tan": math.tan,
                    "asin": math.asin,
                    "acos": math.acos,
                    "atan": math.atan,
                    "log": math.log,
                    "log10": math.log10,
                    "exp": math.exp,
                    "abs": abs,
                    "ceil": math.ceil,
                    "floor": math.floor,
                    "pow": pow,
                    "pi": math.pi,
                    "e": math.e,
                    "__builtins__": {}
                }
                
                try:
                    result = eval(safe_expr, safe_dict, {})
                    # 格式化结果
                    if isinstance(result, float):
                        if result.is_integer():
                            result = int(result)
                        else:
                            result = round(result, 8)  # 保留8位小数
                    return f"{safe_expr} = {result}"
                except ZeroDivisionError:
                    return "错误：除数不能为零"
                except ValueError as e:
                    return f"错误：数学运算错误 - {str(e)}"
                except:
                    pass
            
            # 优先尝试计算完整的数学表达式（支持括号和运算符优先级）
            # 提取可能的数学表达式
            expr_match = re.search(r'[计算算]?\s*[:：]?\s*([\d+\-*/().%\s]+)', question)
            if expr_match:
                safe_expr = expr_match.group(1).strip()
            else:
                safe_expr = re.sub(r'[^0-9+\-*/.()%\s]', '', question)
            
            # 验证表达式安全性并计算
            if safe_expr and any(op in safe_expr for op in ['+', '-', '*', '/', '%', '**']):
                # 检查括号匹配
                if safe_expr.count('(') == safe_expr.count(')'):
                    try:
                        # 使用eval计算，但限制在安全的数学运算范围内
                        result = eval(safe_expr, {"__builtins__": {}}, {})
                        # 格式化结果
                        if isinstance(result, float):
                            if result.is_integer():
                                result = int(result)
                            else:
                                result = round(result, 6)  # 保留6位小数
                        return f"{safe_expr} = {result}"
                    except ZeroDivisionError:
                        return "错误：除数不能为零"
                    except:
                        pass
            
            # 如果上面的方法失败，尝试特殊模式匹配
            special_patterns = [
                (r'(\d+(?:\.\d+)?)\s*\^\s*(\d+(?:\.\d+)?)', lambda m: f"{m.group(1)}^{m.group(2)} = {float(m.group(1)) ** float(m.group(2))}"),
                (r'(\d+(?:\.\d+)?)\s*的\s*(\d+(?:\.\d+)?)\s*次方', lambda m: f"{m.group(1)}^{m.group(2)} = {float(m.group(1)) ** float(m.group(2))}"),
            ]
            
            for pattern, handler in special_patterns:
                match = re.search(pattern, question)
                if match:
                    return handler(match)
                    
        except Exception as e:
            return None
        
        return None
    
    def handle_time(self, question):
        """处理时间日期查询"""
        now = datetime.now()
        
        time_keywords = {
            '现在几点': now.strftime("现在是 %Y年%m月%d日 %H:%M:%S"),
            '今天几号': now.strftime("今天是 %Y年%m月%d日"),
            '今天星期几': f"今天是星期{['一', '二', '三', '四', '五', '六', '日'][now.weekday()]}",
            '今天日期': now.strftime("今天是 %Y年%m月%d日"),
            '当前时间': now.strftime("当前时间：%H:%M:%S"),
            '年份': f"今年是 {now.year} 年",
            '月份': f"现在是 {now.month} 月",
        }
        
        for keyword, response in time_keywords.items():
            if keyword in question:
                return response
        
        # 计算日期差
        if '多少天' in question:
            # 简单的日期计算示例
            if '新年' in question or '元旦' in question:
                new_year = datetime(now.year + 1, 1, 1)
                days = (new_year - now).days
                return f"距离新年还有 {days} 天"
            elif '春节' in question:
                # 简化处理，假设春节在2月1日
                spring_festival = datetime(now.year + 1, 2, 1)
                if now.month >= 2:
                    spring_festival = datetime(now.year + 1, 2, 1)
                else:
                    spring_festival = datetime(now.year, 2, 1)
                days = abs((spring_festival - now).days)
                return f"距离春节大约还有 {days} 天"
        
        return None
    
    def handle_conversion(self, question):
        """处理单位转换"""
        # 长度转换
        length_patterns = [
            (r'(\d+(?:\.\d+)?)\s*米.*?厘米', lambda x: f"{x}米 = {x * 100}厘米"),
            (r'(\d+(?:\.\d+)?)\s*厘米.*?米', lambda x: f"{x}厘米 = {x / 100}米"),
            (r'(\d+(?:\.\d+)?)\s*千米.*?米', lambda x: f"{x}千米 = {x * 1000}米"),
            (r'(\d+(?:\.\d+)?)\s*米.*?千米', lambda x: f"{x}米 = {x / 1000}千米"),
        ]
        
        # 重量转换
        weight_patterns = [
            (r'(\d+(?:\.\d+)?)\s*千克.*?克', lambda x: f"{x}千克 = {x * 1000}克"),
            (r'(\d+(?:\.\d+)?)\s*克.*?千克', lambda x: f"{x}克 = {x / 1000}千克"),
            (r'(\d+(?:\.\d+)?)\s*吨.*?千克', lambda x: f"{x}吨 = {x * 1000}千克"),
        ]
        
        # 温度转换
        temp_patterns = [
            (r'(\d+(?:\.\d+)?)\s*摄氏度.*?华氏度', lambda x: f"{x}°C = {x * 9/5 + 32}°F"),
            (r'(\d+(?:\.\d+)?)\s*华氏度.*?摄氏度', lambda x: f"{x}°F = {(x - 32) * 5/9}°C"),
        ]
        
        all_patterns = length_patterns + weight_patterns + temp_patterns
        
        for pattern, converter in all_patterns:
            match = re.search(pattern, question)
            if match:
                try:
                    value = float(match.group(1))
                    return converter(value)
                except:
                    continue
        
        return None
    
    def handle_text_processing(self, question_lower, original_question):
        """处理文本处理请求"""
        if '大写' in question_lower:
            # 提取要转换的文本
            text_match = re.search(r'["\']([^"\']+)["\']', original_question)
            if text_match:
                text = text_match.group(1)
                return f'"{text}" 转为大写："{text.upper()}"'
        
        if '小写' in question_lower:
            text_match = re.search(r'["\']([^"\']+)["\']', original_question)
            if text_match:
                text = text_match.group(1)
                return f'"{text}" 转为小写："{text.lower()}"'
        
        if '字符数' in question_lower or '长度' in question_lower:
            text_match = re.search(r'["\']([^"\']+)["\']', original_question)
            if text_match:
                text = text_match.group(1)
                return f'"{text}" 的字符数：{len(text)}'
        
        if '反转' in question_lower or '倒序' in question_lower:
            text_match = re.search(r'["\']([^"\']+)["\']', original_question)
            if text_match:
                text = text_match.group(1)
                return f'"{text}" 反转后："{text[::-1]}"'
        
        return None
    
    def handle_system_info(self, question):
        """处理系统信息查询"""
        if '系统' in question or '电脑' in question:
            import platform
            system_info = f"操作系统：{platform.system()} {platform.release()}\n"
            system_info += f"处理器：{platform.processor()}\n"
            system_info += f"Python版本：{platform.python_version()}"
            return system_info
        
        if '磁盘' in question or '硬盘' in question:
            try:
                import shutil
                total, used, free = shutil.disk_usage('.')
                total_gb = total // (1024**3)
                used_gb = used // (1024**3)
                free_gb = free // (1024**3)
                return f"磁盘空间：总计 {total_gb}GB，已用 {used_gb}GB，可用 {free_gb}GB"
            except:
                return "无法获取磁盘信息"
        
        if '内存' in question:
            try:
                import psutil
                memory = psutil.virtual_memory()
                total_gb = memory.total // (1024**3)
                used_gb = memory.used // (1024**3)
                return f"内存：总计 {total_gb}GB，已用 {used_gb}GB，使用率 {memory.percent}%"
            except ImportError:
                return "需要安装 psutil 库来查看内存信息"
            except:
                return "无法获取内存信息"
        
        return None
    
    def handle_general_qa(self, question):
        """处理通用问答"""
        question_clean = question.strip('？?！!。.')
        
        # 精确匹配
        if question_clean in self.general_qa:
            return self.general_qa[question_clean]
        
        # 模糊匹配
        for key, value in self.general_qa.items():
            if key in question or any(word in question for word in key.split()):
                return value
        
        # 关键词匹配
        if any(word in question for word in ['你好', 'hello', 'hi']):
            return "你好！我是你的本地助手，有什么可以帮助你的吗？"
        
        if any(word in question for word in ['谢谢', 'thank', '感谢']):
            return "不客气！很高兴能帮助到你。"
        
        if any(word in question for word in ['再见', 'bye', '拜拜']):
            return "再见！有需要随时找我。"
        
        return None
    
    def search_private_knowledge(self, question, match_mode="1"):
        """搜索私有词库
        
        Args:
            question: 用户问题
            match_mode: 匹配模式
                0 - 完整匹配
                1 - 智能匹配（默认）
                2 - 模糊匹配
                3 - 结尾匹配
                4 - 开头匹配
        """
        if not self.db_conn:
            return None
            
        cursor = self.db_conn.cursor()
        question_lower = question.lower().strip()
        
        try:
            if match_mode == "0":  # 完整匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE LOWER(TRIM(question)) = ?
                    LIMIT 1
                ''', (question_lower,))
                
            elif match_mode == "1":  # 智能匹配（使用关键词匹配）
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
                    
            elif match_mode == "2":  # 模糊匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE LOWER(question) LIKE ? OR LOWER(keywords) LIKE ?
                    ORDER BY LENGTH(question) ASC
                    LIMIT 1
                ''', (f'%{question_lower}%', f'%{question_lower}%'))
                
            elif match_mode == "3":  # 结尾匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE ? LIKE '%' || LOWER(TRIM(question))
                    LIMIT 1
                ''', (question_lower,))
                
            elif match_mode == "4":  # 开头匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE ? LIKE LOWER(TRIM(question)) || '%'
                    LIMIT 1
                ''', (question_lower,))
            else:
                return None
            
            result = cursor.fetchone()
            if result:
                answer, matched_question = result
                match_type_names = {
                    "0": "完整匹配",
                    "1": "智能匹配", 
                    "2": "模糊匹配",
                    "3": "结尾匹配",
                    "4": "开头匹配"
                }
                
                # 如果匹配的问题与原问题不完全相同，显示匹配信息
                if matched_question.lower().strip() != question_lower:
                    return f"[私有词库-{match_type_names.get(match_mode, '未知')}] 匹配到：「{matched_question}」\n\n{answer}"
                else:
                    return f"[私有词库-{match_type_names.get(match_mode, '未知')}] {answer}"
                
        except Exception as e:
            print(f"Debug: 私有词库搜索错误: {e}")
            return None
        
        return None
    def search_private_knowledge(self, question, match_mode="1"):
        """搜索私有词库
        
        Args:
            question: 用户问题
            match_mode: 匹配模式
                0 - 完整匹配
                1 - 智能匹配（默认）
                2 - 模糊匹配
                3 - 结尾匹配
                4 - 开头匹配
        """
        if not self.db_conn:
            return None
            
        cursor = self.db_conn.cursor()
        question_lower = question.lower().strip()
        
        try:
            if match_mode == "0":  # 完整匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE LOWER(TRIM(question)) = ?
                    LIMIT 1
                ''', (question_lower,))
                
            elif match_mode == "1":  # 智能匹配（使用关键词匹配）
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
                    
            elif match_mode == "2":  # 模糊匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE LOWER(question) LIKE ? OR LOWER(keywords) LIKE ?
                    ORDER BY LENGTH(question) ASC
                    LIMIT 1
                ''', (f'%{question_lower}%', f'%{question_lower}%'))
                
            elif match_mode == "3":  # 结尾匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE ? LIKE '%' || LOWER(TRIM(question))
                    LIMIT 1
                ''', (question_lower,))
                
            elif match_mode == "4":  # 开头匹配
                cursor.execute('''
                    SELECT answer, question FROM private_knowledge 
                    WHERE ? LIKE LOWER(TRIM(question)) || '%'
                    LIMIT 1
                ''', (question_lower,))
            else:
                return None
            
            result = cursor.fetchone()
            if result:
                answer, matched_question = result
                match_type_names = {
                    "0": "完整匹配",
                    "1": "智能匹配", 
                    "2": "模糊匹配",
                    "3": "结尾匹配",
                    "4": "开头匹配"
                }
                
                # 如果匹配的问题与原问题不完全相同，显示匹配信息
                if matched_question.lower().strip() != question_lower:
                    return f"[私有词库-{match_type_names.get(match_mode, '未知')}] 匹配到：「{matched_question}」\n\n{answer}"
                else:
                    return f"[私有词库-{match_type_names.get(match_mode, '未知')}] {answer}"
                
        except Exception as e:
            print(f"Debug: 私有词库搜索错误: {e}")
            return None
        
        return None

    def process_question(self, question, private_match_mode="1"):
        """处理问题的主入口
        
        Args:
            question: 用户问题
            private_match_mode: 私有词库匹配模式
        """
        question_lower = question.lower().strip()
        
        # 1. 优先检查私有词库
        private_result = self.search_private_knowledge(question, private_match_mode)
        if private_result:
            return private_result
        
        # 2. 数学计算
        math_result = self.handle_math(question_lower)
        if math_result:
            return f"[计算器] {math_result}"
        
        # 3. 时间日期查询
        time_result = self.handle_time(question_lower)
        if time_result:
            return f"[时间助手] {time_result}"
        
        # 4. 单位转换
        convert_result = self.handle_conversion(question_lower)
        if convert_result:
            return f"[单位转换] {convert_result}"
        
        # 5. 文本处理
        text_result = self.handle_text_processing(question_lower, question)
        if text_result:
            return f"[文本处理] {text_result}"
        
        # 6. 系统信息
        system_result = self.handle_system_info(question_lower)
        if system_result:
            return f"[系统信息] {system_result}"
        
        # 7. 通用问答
        general_result = self.handle_general_qa(question_lower)
        if general_result:
            return f"[知识库] {general_result}"
        
        return None