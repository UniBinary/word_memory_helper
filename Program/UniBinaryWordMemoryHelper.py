import sys
import random
import re
import os
import json
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QScrollArea, QCheckBox, QMessageBox, QFrame, QStackedWidget, QListWidget)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

class UniBinaryApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowIcon(QIcon('icon.ico')) # 设置应用图标

        self.settings_file = 'settings.json'
        self.settings = self.load_settings()

        self.words_data = []
        self.current_mode = ""
        self.is_practicing = False  # 状态追踪：是否正在练习中 [1, 2]
        self.last_sidebar_index = 0 # 记录上一次的索引 [2]

        self.sayings = []
        # 5. 预载入名言数据[3-6]
        with open('FamousSayings.txt', 'r', encoding='utf-8') as f:
            lines = f.readlines()
            for line in lines:
                en, cn = line.strip().split('||')
                self.sayings.append((en.strip(), cn.strip()))

        self.init_ui()
        self.load_words_from_md() # [7, 8]

    def init_ui(self):
        # 1. 换个字体 (微软雅黑) 且 7. 背景换成淡黄色 [9, 10]
        self.setWindowTitle('UniBinary单词记忆辅助系统')
        self.setGeometry(100, 100, 1100, 800)
        
        # 6. 圆滑按钮样式 & 9. 随窗口缩放布局 [9, 11]
        self.setStyleSheet("""
            QMainWindow { background-color: #F5F5F5; }
            QWidget { font-family: 'Microsoft YaHei'; }

            QListWidget { 
                background-color: #2C3E50;
                border: none;
                outline: none;
                color: #ECF0F1;
            }

            QListWidget::item { 
                padding: 15px;
                height: 50px;
                border-left: 5px solid transparent;
            }

            QListWidget::item:hover { 
                background-color: #34495E; 
            }

            QListWidget::item:selected { 
                background-color: #3498DB; 
                color: white;
                border-left: 5px solid #FFFFFF;
            }

            QPushButton {
                border-radius: 15px;
                background-color: #3498DB;
                color: white;
                padding: 8px;
            }
            QPushButton:hover { background-color: #2980B9; }
            QLineEdit { border: 2px solid #BDC3C7; border-radius: 10px; padding: 5px; background: white; }
        """)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)

        # 2. 把主界面加到边栏中 [11, 12]
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(180)
        self.sidebar.addItems(["首页", "中译英", "英译中", "设置", "重置"]) 
        self.sidebar.currentRowChanged.connect(self.switch_function)
        self.sidebar.setFont(QFont('Microsoft YaHei', 12))
        self.main_layout.addWidget(self.sidebar)

        self.stacked_widget = QStackedWidget()
        self.main_layout.addWidget(self.stacked_widget)

        # --- 页面 1: 主界面 --- [13, 14]
        self.home_page = QWidget()
        home_layout = QVBoxLayout(self.home_page)
        self.title_label = QLabel("UniBinary单词记忆辅助系统")
        self.title_label.setFont(QFont('Microsoft YaHei', 32, QFont.Bold))
        self.title_label.setAlignment(Qt.AlignCenter)

        # 5. 随机名人名言 (蓝色英文，绿色中文) [13, 15]
        s_en, s_cn = random.choice(self.sayings)
        self.en_label = QLabel(s_en)
        self.en_label.setStyleSheet("color: #1976D2; font-style: italic;")
        self.en_label.setFont(QFont('Microsoft YaHei', 18))
        self.en_label.setAlignment(Qt.AlignCenter)
        self.en_label.setWordWrap(True)
        
        self.cn_label = QLabel(s_cn)
        self.cn_label.setStyleSheet("color: #388E3C;")
        self.cn_label.setFont(QFont('Microsoft YaHei', 16))
        self.cn_label.setAlignment(Qt.AlignCenter)

        home_layout.addStretch(2)
        home_layout.addWidget(self.title_label)
        home_layout.addSpacing(40)
        home_layout.addWidget(self.en_label)
        home_layout.addWidget(self.cn_label)
        home_layout.addStretch(3)
        self.stacked_widget.addWidget(self.home_page)

        # --- 页面 2: 准备界面 --- [15, 16]
        self.prepare_page = QWidget()
        prepare_layout = QVBoxLayout(self.prepare_page)
        self.start_btn = QPushButton("开始练习")
        self.start_btn.setFixedSize(200, 60)
        self.start_btn.setFont(QFont('Microsoft YaHei', 18))
        self.start_btn.clicked.connect(self.start_practice)
        prepare_layout.addStretch()
        prepare_layout.addWidget(self.start_btn, 0, Qt.AlignCenter)
        prepare_layout.addStretch()
        self.stacked_widget.addWidget(self.prepare_page)

        # --- 页面 3: 练习界面 --- [16, 17]
        self.practice_page = QWidget()
        p_layout = QVBoxLayout(self.practice_page)
        
        # 3. 英译中练习的音标用蓝色字 [18, 19]
        self.phonetic_label = QLabel('')
        self.phonetic_label.setStyleSheet("color: blue;")
        self.phonetic_label.setAlignment(Qt.AlignCenter)
        self.phonetic_label.setFont(QFont('Microsoft YaHei', 20))

        self.q_label = QLabel('')
        self.q_label.setAlignment(Qt.AlignCenter)
        self.q_label.setFont(QFont('Microsoft YaHei', 34, QFont.Bold))

        self.pos_label = QLabel('')
        self.pos_label.setAlignment(Qt.AlignCenter)
        self.pos_label.setFont(QFont('Microsoft YaHei', 20))

        self.answer_input = QLineEdit()
        self.answer_input.setFixedWidth(400)
        self.answer_input.setFont(QFont('Microsoft YaHei', 18))
        self.answer_input.returnPressed.connect(self.next_word)

        # 3. 确定键：长缩短，宽加长 (220x60) [19, 20]
        self.confirm_word_btn = QPushButton("确定")
        self.confirm_word_btn.setFixedSize(220, 60)
        self.confirm_word_btn.setFont(QFont('Microsoft YaHei', 16, QFont.Bold))
        self.confirm_word_btn.clicked.connect(self.next_word)

        # 3. 进度显示 (红色字) [20]
        self.progress_label = QLabel('1/10')
        self.progress_label.setStyleSheet("color: red;")
        self.progress_label.setFont(QFont('Microsoft YaHei', 14))

        p_layout.addStretch(1)
        p_layout.addWidget(self.phonetic_label)
        p_layout.addWidget(self.q_label)
        p_layout.addWidget(self.pos_label)
        p_layout.addWidget(self.answer_input, 0, Qt.AlignCenter)
        p_layout.addSpacing(20)
        p_layout.addWidget(self.confirm_word_btn, 0, Qt.AlignCenter)
        p_layout.addWidget(self.progress_label, 0, Qt.AlignCenter)
        p_layout.addStretch(1)
        self.stacked_widget.addWidget(self.practice_page)

        # --- 页面 4: 结果界面 --- [21, 22]
        self.result_page = QWidget()
        res_layout = QVBoxLayout(self.result_page)
        self.scroll_area = QScrollArea()
        self.scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_widget)
        self.scroll_area.setWidget(self.scroll_widget)
        self.scroll_area.setWidgetResizable(True)
        res_layout.addWidget(self.scroll_area)
        
        self.final_confirm_btn = QPushButton("确定")
        self.final_confirm_btn.setFixedSize(150, 50)
        self.final_confirm_btn.clicked.connect(self.show_finish_popup)
        res_layout.addWidget(self.final_confirm_btn, 0, Qt.AlignCenter)
        self.stacked_widget.addWidget(self.result_page)

        # 设置
        self.settings_page = QWidget()
        settings_layout = QVBoxLayout(self.settings_page)

        # 1. 单词数量设置
        count_layout = QHBoxLayout()
        self.count_label = QLabel("一次练习的单词数量：")
        self.word_count_input = QLineEdit(str(self.settings["word_count"]))
        count_layout.addWidget(self.count_label)
        count_layout.addWidget(self.word_count_input)
        settings_layout.addLayout(count_layout)
        
        # 2. 词库范围设置
        self.scope_label = QLabel("练习单词范围：")
        self.level2_cb = QCheckBox("二级词汇 (Level2WordBase.md)")
        self.level2_cb.setChecked(self.settings["use_level2"])
        self.custom_cb = QCheckBox("自定义词汇 (CustomWordBase.md)")
        self.custom_cb.setChecked(self.settings["use_custom"])
        
        settings_layout.addWidget(self.scope_label)
        settings_layout.addWidget(self.level2_cb)
        settings_layout.addWidget(self.custom_cb)
        
        # 保存按钮
        self.save_set_btn = QPushButton("保存设置")
        self.save_set_btn.clicked.connect(self.save_settings)
        settings_layout.addWidget(self.save_set_btn)
        settings_layout.addStretch()
        
        self.stacked_widget.addWidget(self.settings_page) # 索引为3

        # --- 页面 5: 重置界面 --- [23, 24]
        self.reset_page = QWidget()
        reset_layout = QVBoxLayout(self.reset_page)
        self.do_reset_btn = QPushButton("重置所有熟练度")
        self.do_reset_btn.setObjectName("reset_btn")
        self.do_reset_btn.setFixedSize(250, 70)
        self.do_reset_btn.setFont(QFont('Microsoft YaHei', 18))
        self.do_reset_btn.clicked.connect(self.reset_proficiency)
        reset_layout.addStretch()
        reset_layout.addWidget(self.do_reset_btn, 0, Qt.AlignCenter)
        reset_layout.addStretch()
        self.stacked_widget.addWidget(self.reset_page)

        # 默认显示首页 [11]
        self.sidebar.setCurrentRow(0)

    # --- 核心逻辑 ---

    # 增加一个重写函数，捕获窗口缩放事件
    def resizeEvent(self, event):
        # 1. 计算缩放比例 (基准宽度为 1100) [1]
        ratio = self.width() / 1100.0
        
        # 2. 定义字体缩放辅助函数
        def update_font(widget, original_size, bold=False, italic=False):
            if hasattr(self, widget):
                font = QFont('Microsoft YaHei', int(original_size * ratio))
                if bold: font.setBold(True)
                if italic: font.setItalic(True)
                getattr(self, widget).setFont(font)

        # --- 缩放侧边栏 --- [9]
        self.sidebar.setFixedWidth(int(180 * ratio))
        update_font('sidebar', 12)

        # --- 缩放首页组件 --- [4, 5]
        update_font('title_label', 32, bold=True)
        update_font('en_label', 18, italic=True)
        update_font('cn_label', 16)

        # --- 缩放按钮和输入框 (包含固定尺寸的调整) --- [2, 3, 6, 8, 10]
        # 开始练习按钮 [2]
        self.start_btn.setFixedSize(int(200 * ratio), int(60 * ratio))
        update_font('start_btn', 18)

        # 练习界面的输入框和按钮 [3, 10]
        self.answer_input.setFixedWidth(int(400 * ratio))
        update_font('answer_input', 18)
        self.confirm_word_btn.setFixedSize(int(220 * ratio), int(60 * ratio))
        update_font('confirm_word_btn', 16, bold=True)
        
        # 练习界面的标签 [2, 3, 10]
        update_font('phonetic_label', 20)
        update_font('q_label', 34, bold=True)
        update_font('pos_label', 20)
        update_font('progress_label', 14)

        # 设置界面的组件 [7, 8]
        update_font('count_label', 12)
        update_font('word_count_input', 12)
        update_font('scope_label', 12)
        update_font('level2_cb', 12)
        update_font('custom_cb', 12)
        update_font('save_set_btn', 12)

        # 重置按钮 [8, 11]
        self.do_reset_btn.setFixedSize(int(250 * ratio), int(70 * ratio))
        update_font('do_reset_btn', 18)

        super().resizeEvent(event)

    def load_settings(self):
        """加载设置，如果不存在则创建默认设置"""
        default_settings = {
            "word_count": 10,
            "use_level2": True,
            "use_custom": False
        }
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return default_settings
        return default_settings

    def save_settings(self):
        """将当前UI中的设置保存到文件"""
        try:
            QMessageBox.information(self, "提示", "设置已保存！")
            count = int(self.word_count_input.text())
            self.settings["word_count"] = count
            self.settings["use_level2"] = self.level2_cb.isChecked()
            self.settings["use_custom"] = self.custom_cb.isChecked()
            
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=4)
            
            # 更改设置后重新加载词库
            self.load_words_from_md()
        except ValueError:
            QMessageBox.warning(self, "错误", "请输入有效的单词数量！")

    def switch_function(self, index):
        # 4. 跳转拦截询问逻辑 [2, 25]
        if self.is_practicing:
            reply = QMessageBox.question(self, '警告', 
                '跳转将会失去所有当前练习进度，是否真的要跳转？',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.No:
                self.sidebar.blockSignals(True)
                self.sidebar.setCurrentRow(self.last_sidebar_index)
                self.sidebar.blockSignals(False)
                return

        self.is_practicing = False 
        self.last_sidebar_index = index
        
        if index == 0: self.stacked_widget.setCurrentWidget(self.home_page)
        elif index == 1: 
            self.current_mode = "CtoE"
            self.stacked_widget.setCurrentWidget(self.prepare_page)
        elif index == 2:
            self.current_mode = "EtoC"
            self.stacked_widget.setCurrentWidget(self.prepare_page)
        elif index == 3: # 新增：设置页面
            self.stacked_widget.setCurrentWidget(self.settings_page)
        elif index == 4: # 修改：重置页面变为索引4
            self.stacked_widget.setCurrentWidget(self.reset_page)

    def load_words_from_md(self):
        self.words_data = []
        files_to_load = []
        if self.settings.get("use_level2"): files_to_load.append('Level2WordBase.md')
        if self.settings.get("use_custom"): files_to_load.append('CustomWordBase.md')
        
        for file_name in files_to_load:
            if not os.path.exists(file_name): continue
            try:
                with open(file_name, 'r', encoding='utf-8') as file:
                    lines = file.read().split('\n')
                    header = []
                    in_table = False
                    for line in lines:
                        if line.strip().startswith('|') and '---' not in line:
                            if not in_table:
                                in_table = True
                                header = [cell.strip() for cell in line.split('|')[1:-1]]
                            else:
                                cells = [cell.strip() for cell in line.split('|')[1:-1]]
                                if len(cells) == len(header):
                                    word_data = {header[i]: cells[i] for i in range(len(header))}
                                    # 统一使用md中的列名
                                    word_data['熟练度'] = int(word_data.get('熟练度') or 50)
                                    word_data['常用性'] = int(word_data.get('常用性') or 50)
                                    word_data['file_source'] = file_name # 标记来源以便保存
                                    self.words_data.append(word_data)
            except Exception as e:
                print(f"解析 {file_name} 失败: {e}")

    def start_practice(self):
        # 抽词逻辑 [29, 30]
        count = self.settings['word_count'] # 从设置获取数量
        if len(self.words_data) < count:
            QMessageBox.warning(self, '提示', f'词库单词不足{count}个！')
            return

        self.is_practicing = True


        # --- 新增：权重计算逻辑 ---
        # 熟练度越低权重越高 (101-熟练度)，常用性越高权重越高 (常用性)
        # 为当前池子里的每个单词计算实时权重
        weights = []
        for w in self.words_data:
            # 熟练度(0-100)，常用性(0-100) [2]
            w_weight = (101 - int(w['熟练度'])) * (int(w['常用性']) + 1)
            weights.append(w_weight)

        # 根据权重抽取单词
        self.selected_words = random.choices(self.words_data, weights=weights, k=count)
        # -----------------------


        self.selected_positions = []
        for word in self.selected_words:
            pos_list = [p for p in ['名词','动词','形容词','副词','连词','介词'] if word.get(p)]
            self.selected_positions.append(random.choice(pos_list) if pos_list else '名词')
        
        self.current_word_index = 0
        self.user_answers = []
        self.show_current_word() # [31, 32]
        self.stacked_widget.setCurrentWidget(self.practice_page)

    def show_current_word(self):
        count = self.settings['word_count'] # 从设置获取数量
        if self.current_word_index < count:
            word_data = self.selected_words[self.current_word_index]
            pos = self.selected_positions[self.current_word_index]
            self.pos_label.setText(f"[{pos}]")
            self.progress_label.setText(f"{self.current_word_index + 1}/{count}")
            self.answer_input.clear()
            self.answer_input.setFocus()
            
            if self.current_mode == "CtoE":
                self.q_label.setText(word_data.get(pos, ''))
                self.phonetic_label.hide()
            else:
                self.q_label.setText(word_data['单词'])
                self.phonetic_label.setText(word_data.get('音标', ''))
                self.phonetic_label.show()
        else:
            self.show_results() # [33, 34]

    def next_word(self):
        self.user_answers.append(self.answer_input.text().strip())
        self.current_word_index += 1
        self.show_current_word()

    def show_results(self):
        ratio = self.width() / 1100.0
        count = self.settings['word_count'] # 从设置获取数量
        # 8. 对答案界面配色优化 (用户橘色，标准红色，音标蓝色，字体放大) [33, 35, 36]
        for i in reversed(range(self.scroll_layout.count())):
            self.scroll_layout.itemAt(i).widget().deleteLater()
        
        self.checkboxes = []
        for i in range(count):
            word_data = self.selected_words[i]
            user_ans = self.user_answers[i]
            pos = self.selected_positions[i]
            
            frame = QFrame()
            frame.setStyleSheet("background-color: white; border-radius: 10px; margin: 5px; border: 1px solid #E0E0E0;")
            lay = QVBoxLayout(frame)
            
            # 音标颜色处理
            ph = f" <span style='color:blue;'>{word_data.get('音标','')}</span>" if word_data.get('音标') else ""
            
            if self.current_mode == "CtoE":
                standard = word_data['单词']
                info = f"中文: {word_data.get(pos)} [{pos}]{ph}"
            else:
                standard = word_data.get(pos)
                info = f"单词: {word_data['单词']} [{pos}]{ph}"
                
            info_label = QLabel(info)
            info_label.setFont(QFont('Microsoft YaHei', int(16 * ratio), QFont.Bold))
            lay.addWidget(info_label)
            
            # 用户输入用橘色，标准答案用红色
            u_label = QLabel(f"您的答案: <span style='color:#FF9800;'>{user_ans}</span>")
            s_label = QLabel(f"标准答案: <span style='color:#F44336;'>{standard}</span>")
            u_label.setFont(QFont('Microsoft YaHei', int(16 * ratio)))
            s_label.setFont(QFont('Microsoft YaHei', int(16 * ratio)))
            
            lay.addWidget(u_label)
            lay.addWidget(s_label)
            
            cb = QCheckBox("我答对了")
            cb.setFont(QFont('Microsoft YaHei', int(14 * ratio)))
            cb.setChecked(True)
            self.checkboxes.append(cb)
            lay.addWidget(cb)
            self.scroll_layout.addWidget(frame)
            
        self.stacked_widget.setCurrentWidget(self.result_page)

    def show_finish_popup(self):
        count = self.settings['word_count'] # 从设置获取数量
        # 熟练度更新 [36, 37]
        correct_count = sum(1 for cb in self.checkboxes if cb.isChecked())
        for i, cb in enumerate(self.checkboxes):
            word_data = self.selected_words[i]
            if cb.isChecked():
                word_data['熟练度'] = min(100, word_data['熟练度'] + 5)
            else:
                word_data['熟练度'] = max(0, word_data['熟练度'] - 5)
        
        self.save_to_md() # [7, 38]
        
        reply = QMessageBox.question(self, '学习完成', 
            f'熟练度已变更！\n正确率：{correct_count}/{count}\n\n是否再次开始练习？',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            
        if reply == QMessageBox.Yes:
            self.start_practice()
        else:
            self.is_practicing = False
            self.stacked_widget.setCurrentWidget(self.prepare_page)

    def save_to_md(self):
        # 逻辑修改：根据 file_source 分类保存 [3, 4]
        try:
            # 找出所有涉及到的目标文件
            target_files = set(w['file_source'] for w in self.words_data)
            
            for file_name in target_files:
                if not os.path.exists(file_name): continue
                
                with open(file_name, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 仅处理属于当前文件的单词
                words_in_this_file = [w for w in self.words_data if w['file_source'] == file_name]
                
                for word_data in words_in_this_file:
                    word = word_data['单词']
                    new_p = str(word_data['熟练度'])
                    # 使用正则匹配该文件中对应的行并替换熟练度列 [3]
                    pattern = rf'(\|.*?{re.escape(word)}.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|)(\s*?\d*\s*?)(\|)'
                    content = re.sub(pattern, rf'\1 {new_p:>3} \3', content)
                
                with open(file_name, 'w', encoding='utf-8') as f:
                    f.write(content)
            print("所有词库文件更新成功")
        except Exception as e:
            print(f"保存失败: {e}")

    def reset_proficiency(self):
        # 修改：同时重置两个词库文件 [4, 5]
        reply = QMessageBox.warning(self, '警告', '确定要将所有词库的单词熟练度重置为50吗？', 
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                target_files = ['Level2WordBase.md', 'CustomWordBase.md']
                pattern = r'(\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|.*?\|)(\s*?\d*\s*?)(\|)'
                
                for file_name in target_files:
                    if not os.path.exists(file_name): continue
                    
                    with open(file_name, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    
                    new_lines = []
                    for line in lines:
                        if line.strip().startswith('|') and '---' not in line and '单词' not in line:
                            new_lines.append(re.sub(pattern, r'\1 50 \3', line))
                        else:
                            new_lines.append(line)
                    
                    with open(file_name, 'w', encoding='utf-8') as f:
                        f.writelines(new_lines)

                self.load_words_from_md() # 重新加载数据到内存
                QMessageBox.information(self, '成功', '所有词库熟练度已重置为50！')
            except Exception as e:
                QMessageBox.warning(self, '错误', f'重置失败: {e}')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = UniBinaryApp()
    ex.show()
    sys.exit(app.exec_())