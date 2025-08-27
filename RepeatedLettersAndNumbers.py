import whois
import string
import time
import random
import json
import os

def is_domain_registered(domain, max_retries=3):
    """检查域名是否已注册，带重试机制"""
    for attempt in range(max_retries):
        try:
            w = whois.whois(domain)
            return bool(w.domain_name)
        except whois.parser.PywhoisError:
            return False
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(random.uniform(1, 3))  # 随机延迟
                continue
            print(f"查询 {domain} 时出错: {e}")
            return None

def generate_domain_with_repeat():
    """生成包含2个连续重复字符的域名"""
    chars = string.ascii_lowercase + string.digits  # a-z + 0-9
    
    while True:
        # 随机选择重复字符
        repeat_char = random.choice(chars)
        
        # 随机选择重复位置 (0-2, 1-3, 2-3)
        repeat_positions = random.choice([
            (0, 1),  # 前两位重复
            (1, 2),  # 中间两位重复
            (2, 3),  # 后两位重复
        ])
        
        # 生成域名
        domain_chars = [''] * 4
        
        # 设置重复字符
        domain_chars[repeat_positions[0]] = repeat_char
        domain_chars[repeat_positions[1]] = repeat_char
        
        # 填充其他位置
        for i in range(4):
            if domain_chars[i] == '':
                domain_chars[i] = random.choice(chars)
        
        domain = ''.join(domain_chars) + '.com'
        
        # 验证是否包含重复字符
        if has_consecutive_repeat(domain[:-4]):  # 去掉.com后缀
            return domain

def has_consecutive_repeat(text):
    """检查文本是否包含连续重复字符"""
    for i in range(len(text) - 1):
        if text[i] == text[i + 1]:
            return True
    return False

def generate_random_domains_with_repeat(count, output_file="available_domains.txt", progress_file="progress.json", error_file="error_domains.txt"):
    """生成包含连续重复字符的随机域名进行检测"""
    
    total = count
    checked = 0
    available_count = 0
    error_domains = []
    last_checked_domain = ''
    
    # 加载进度
    try:
        with open(progress_file, 'r') as f:
            progress = json.load(f)
            checked = progress.get('checked', 0)
            available_count = progress.get('available_count', 0)
            last_checked_domain = progress.get('last_checked_domain', '')
            print(f"从断点继续：已检查 {checked} 个域名，最后检查的域名: {last_checked_domain}")
    except FileNotFoundError:
        print("开始新的检测任务，生成包含重复字符的域名")
        checked = 0
        available_count = 0
        last_checked_domain = ''
    
    # 加载错误域名列表
    try:
        with open(error_file, 'r') as f:
            error_domains = [line.strip() for line in f.readlines()]
            if error_domains:
                print(f"发现 {len(error_domains)} 个之前出错的域名，将优先重新检测")
    except FileNotFoundError:
        error_domains = []
    
    # 生成域名列表
    all_combinations = []
    print(f"正在生成 {count} 个包含重复字符的域名...")
    
    # 生成域名
    for _ in range(count):
        domain = generate_domain_with_repeat()
        all_combinations.append(domain)
    
    # 如果有错误域名，优先检测
    if error_domains:
        print("优先检测之前出错的域名...")
        for domain in error_domains:
            if domain in all_combinations:
                all_combinations.remove(domain)
                all_combinations.insert(0, domain)
    
    # 如果从断点继续，跳过已检查的域名
    if last_checked_domain and last_checked_domain in all_combinations:
        try:
            last_index = all_combinations.index(last_checked_domain)
            all_combinations = all_combinations[last_index + 1:]
            print(f"从 {last_checked_domain} 之后继续检测")
        except ValueError:
            pass
    
    remaining = len(all_combinations)
    print(f"本次需要检测 {remaining} 个域名")
    
    with open(output_file, 'a') as f, open(error_file, 'w') as ef:
        for i, domain in enumerate(all_combinations):
            try:
                checked += 1
                remaining -= 1
                
                # 计算预计剩余时间
                if checked > 1:
                    avg_time_per_domain = (time.time() - start_time) / (checked - 1)
                    estimated_remaining_time = remaining * avg_time_per_domain
                    hours = int(estimated_remaining_time // 3600)
                    minutes = int((estimated_remaining_time % 3600) // 60)
                    time_info = f"预计剩余: {hours}小时{minutes}分钟"
                else:
                    time_info = "开始检测..."
                
                print(f"正在检测第 {checked}/{total} 个域名: {domain} ({time_info})")
                
                status = is_domain_registered(domain)
                
                if status is False:
                    available_count += 1
                    f.write(f"{domain}\n")
                    f.flush()  # 立即写入磁盘
                    print(f"✅ 发现未注册域名: {domain} (总计: {available_count} 个)")
                elif status is True:
                    print(f"❌ 域名已注册: {domain}")
                else:
                    print(f"⚠️  查询失败: {domain}")
                    error_domains.append(domain)
                    ef.write(f"{domain}\n")
                    ef.flush()
                
                # 每完成一个域名都记录进度
                with open(progress_file, 'w') as pf:
                    json.dump({
                        'checked': checked, 
                        'available_count': available_count,
                        'last_checked_domain': domain,
                        'total_domains': total,
                        'start_time': start_time
                    }, pf)
                
                # 随机延迟，避免被检测
                delay = random.uniform(1.5, 3.0)
                print(f"等待 {delay:.1f} 秒后继续...")
                time.sleep(delay)
                
            except KeyboardInterrupt:
                print(f"\n程序被用户中断，已保存进度到 {domain}")
                return
            except Exception as e:
                print(f"检测 {domain} 时发生未知错误: {e}")
                error_domains.append(domain)
                ef.write(f"{domain}\n")
                ef.flush()
                continue
    
    print(f"\n🎉 检测完成！")
    print(f"总共检查: {checked} 个域名")
    print(f"发现未注册: {available_count} 个")
    print(f"查询失败: {len(error_domains)} 个")
    print(f"结果已保存到: {output_file}")
    if error_domains:
        print(f"错误域名已保存到: {error_file}")

def resume_from_error(error_file="error_domains.txt"):
    """从错误域名文件恢复检测"""
    if not os.path.exists(error_file):
        print("没有找到错误域名文件")
        return
    
    with open(error_file, 'r') as f:
        error_domains = [line.strip() for line in f.readlines()]
    
    if not error_domains:
        print("错误域名文件为空")
        return
    
    print(f"发现 {len(error_domains)} 个错误域名，开始重新检测...")
    
    # 清空错误文件，重新检测
    with open(error_file, 'w') as ef:
        for domain in error_domains:
            try:
                print(f"重新检测: {domain}")
                status = is_domain_registered(domain)
                
                if status is False:
                    print(f"✅ 重新检测成功 - 未注册: {domain}")
                elif status is True:
                    print(f"❌ 重新检测成功 - 已注册: {domain}")
                else:
                    print(f"⚠️  重新检测仍然失败: {domain}")
                    ef.write(f"{domain}\n")
                
                time.sleep(random.uniform(1.5, 3.0))
                
            except Exception as e:
                print(f"重新检测 {domain} 时出错: {e}")
                ef.write(f"{domain}\n")
    
    print("错误域名重新检测完成")

def show_domain_examples():
    """显示一些域名示例"""
    print("\n=== 域名格式示例 ===")
    print("规则：4位字符中必须包含2个连续的重复字符(字母或数字)")
    print("示例域名：")
    
    # 生成一些示例
    examples = []
    for _ in range(10):
        domain = generate_domain_with_repeat()
        examples.append(domain)
    
    for example in examples:
        # 高亮显示重复字符
        domain_part = example[:-4]  # 去掉.com
        highlighted = ""
        for i in range(len(domain_part)):
            if i < len(domain_part) - 1 and domain_part[i] == domain_part[i + 1]:
                highlighted += f"[{domain_part[i]}{domain_part[i+1]}]"
                i += 1  # 跳过下一个字符
            elif i > 0 and domain_part[i] == domain_part[i - 1]:
                continue  # 已经处理过了
            else:
                highlighted += domain_part[i]
        print(f"  {highlighted}.com")
    
    print("=" * 40)

def get_user_input():
    """获取用户输入的检测数量"""
    while True:
        try:
            count = input("请输入要检测的域名数量 (建议1000-10000): ").strip()
            count = int(count)
            if count > 0:
                return count
            else:
                print("请输入大于0的数字")
        except ValueError:
            print("请输入有效的数字")

if __name__ == "__main__":
    print("=== 连续重复字符域名检测工具 ===")
    print("1. 4位字符中必须包含2个连续的重复字符")
    print("2. 字符可以是字母(a-z)或数字(0-9)")
    print("3. 支持断点续传")
    print("4. 自动记录错误域名")
    print("5. 支持从错误处恢复")
    print("=" * 50)
    
    show_domain_examples()
    
    # 获取用户输入的检测数量
    count = get_user_input()
    print(f"将检测 {count} 个包含重复字符的域名")
    
    # 记录开始时间
    start_time = time.time()
    
    # 主检测流程
    try:
        generate_random_domains_with_repeat(count)
    except Exception as e:
        print(f"检测过程中发生错误: {e}")
        print("程序将保存当前进度")
    
    # 询问是否要重新检测错误域名
    print("\n是否要重新检测之前出错的域名？(y/n): ", end="")
    try:
        choice = input().lower().strip()
        if choice in ['y', 'yes', '是']:
            resume_from_error()
    except:
        pass
    
    print("程序结束")