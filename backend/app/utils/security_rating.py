# -*- coding: utf-8 -*-
"""
CWE通用缺陷枚举映射 + CVSS 3.1 官方评级规则
适配AI代码漏洞检测、分类、评级
"""

# ===================== 1. 常用代码漏洞 - CWE标准映射 =====================
# 扩充开发中最常见漏洞，可直接用于项目匹配
CWE_VULN_MAP = {
    # Web/代码注入类
    "SQL注入": "CWE-89",
    "跨站脚本XSS": "CWE-79",
    "路径遍历漏洞": "CWE-22",
    "命令注入": "CWE-78",
    "代码注入": "CWE-94",
    "模板注入": "CWE-1336",

    # 权限与访问控制类
    "未授权访问": "CWE-306",
    "权限绕过": "CWE-285",
    "越权访问": "CWE-1258",
    "缺失访问控制": "CWE-276",

    # 敏感信息与密钥类
    "硬编码密钥": "CWE-798",
    "敏感信息明文存储": "CWE-312",
    "敏感信息明文传输": "CWE-319",

    # 安全配置类
    "不安全的加密算法": "CWE-327",
    "弱密码机制": "CWE-521",
    "缺少会话超时": "CWE-613",

    # 资源与异常类
    "资源未释放": "CWE-459",
    "空指针引用": "CWE-476",
    "整数溢出": "CWE-190"
}

# 反向通过CWE编号获取漏洞名称
CWE_CODE_TO_NAME = {v: k for k, v in CWE_VULN_MAP.items()}

# ===================== 2. CVSS 3.1 官方标准评分&风险等级 =====================
# CVSS 3.1 官方分值区间 0.0 ~ 10.0
# 官方等级划分：None(无)、低危、中危、高危、严重
def get_cvss_rating(score: float) -> dict:
    """
    根据CVSS 3.1官方标准分值，返回等级与中文风险标签
    :param score: CVSS分值 0.0~10.0
    :return: {"score": 分值, "level": 官方等级, "risk_name": 风险中文名}
    """
    # 合法性校验
    if not isinstance(score, float) or score < 0.0 or score > 10.0:
        return {
            "score": score,
            "level": "None",
            "risk_name": "无效分值"
        }

    # CVSS 3.1 官方严格区间
    if 0.0 <= score <= 0.0:
        level = "None"
        risk_name = "无风险"
    elif 0.1 <= score <= 3.9:
        level = "Low"
        risk_name = "低危"
    elif 4.0 <= score <= 6.9:
        level = "Medium"
        risk_name = "中危"
    elif 7.0 <= score <= 8.9:
        level = "High"
        risk_name = "高危"
    elif 9.0 <= score <= 10.0:
        level = "Critical"
        risk_name = "严重"
    else:
        level = "None"
        risk_name = "未知风险"

    return {
        "score": round(score, 1),
        "level": level,
        "risk_name": risk_name
    }

# ===================== 3. 工具方法：根据漏洞名匹配CWE编号 =====================
def get_cwe_code(vuln_name: str) -> str:
    """
    传入漏洞中文名称，返回标准CWE编号
    匹配不到返回 Unknown
    """
    return CWE_VULN_MAP.get(vuln_name, "Unknown")