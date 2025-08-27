import whois
import string
import time
import random
from itertools import product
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

def check_4letter_domains_from_z(output_file="available_domains.txt", progress_file="progress.json", error_file="error_domains.txt"):
    """从z开头的4位字母.com域名开始检测，支持断点续传和错误恢复"""
    
    # 设置起始字母为z
    start_letter = 'z'
    total = 26 ** 3  # 后面3位字母的组合数
    checked = 0
    available_count = 0
    error_domains = []
    last_checked_domain = ''  # 初始化变量
    
    # 加载进度
    try:
        with open(progress_file, 'r') as f:
            progress = json.load(f)
            checked = progress.get('checked', 0)
            available_count = progress.get('available_count', 0)
            last_checked_domain = progress.get('last_checked_domain', '')
            print(f"从断点继续：已检查 {checked} 个域名，最后检查的域名: {last_checked_domain}")
    except FileNotFoundError:
        print("开始新的检测任务，从z开头开始")
        # 确保变量被正确初始化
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
    
    # 生成所有以z开头的4位字母组合
    all_combinations = []
    for combo in product(string.ascii_lowercase, repeat=3):
        domain = start_letter + ''.join(combo) + '.com'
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
    
    print(f"总共需要检测 {len(all_combinations)} 个域名")
    
    with open(output_file, 'a') as f, open(error_file, 'w') as ef:
        for i, domain in enumerate(all_combinations):
            try:
                checked += 1
                print(f"正在检测第 {checked}/{total} 个域名: {domain}")
                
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
                        'total_domains': total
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

if __name__ == "__main__":
    print("=== 4位字母域名检测工具 ===")
    print("1. 从z开头开始检测")
    print("2. 支持断点续传")
    print("3. 自动记录错误域名")
    print("4. 支持从错误处恢复")
    print("=" * 30)
    
    # 主检测流程
    try:
        check_4letter_domains_from_z()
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