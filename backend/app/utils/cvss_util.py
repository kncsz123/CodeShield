from utils.security_rating import get_cvss_rating


def normalize_cvss_score(score) -> float:
    try:
        score = float(score)
    except Exception:
        return 0.0
    if score < 0.0:
        return 0.0
    if score > 10.0:
        return 10.0
    return round(score, 1)


def infer_repair_priority(risk_level_en: str) -> str:
    if risk_level_en in ['Critical', 'High']:
        return 'P1'
    if risk_level_en == 'Medium':
        return 'P2'
    return 'P3'


def build_cvss_vector_fallback(vuln_name: str, description: str = '', exploit_method: str = '') -> dict:
    text = f'{vuln_name} {description} {exploit_method}'

    if any(keyword in text for keyword in ['SQL注入', '命令注入', '代码注入', '模板注入', 'SSRF', '远程']):
        return {
            'cvss_vector': 'AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N',
            'cvss_reason': '漏洞通常可通过网络触发，攻击复杂度低，可能影响数据机密性和完整性。'
        }

    if any(keyword in text for keyword in ['XSS', '跨站脚本']):
        return {
            'cvss_vector': 'AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N',
            'cvss_reason': '漏洞通常需要用户交互，成功后可能影响用户上下文中的机密性和完整性。'
        }

    if any(keyword in text for keyword in ['路径遍历', '文件读取', '任意文件']):
        return {
            'cvss_vector': 'AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N',
            'cvss_reason': '漏洞通常可远程触发，主要影响敏感文件或数据的机密性。'
        }

    if any(keyword in text for keyword in ['硬编码密钥', '敏感信息', '明文']):
        return {
            'cvss_vector': 'AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N',
            'cvss_reason': '漏洞主要导致敏感信息泄露，通常依赖代码或配置访问权限。'
        }

    if any(keyword in text for keyword in ['权限', '越权', '访问控制', '未授权']):
        return {
            'cvss_vector': 'AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N',
            'cvss_reason': '漏洞通常与权限校验缺失有关，可能影响数据机密性和完整性。'
        }

    return {
        'cvss_vector': 'AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:N',
        'cvss_reason': '未获得模型明确 CVSS 向量，按常见代码漏洞影响进行保守估计。'
    }


def normalize_cvss_info(vuln: dict) -> dict:
    score = normalize_cvss_score(vuln.get('cvss_score', 0.0))
    rating = get_cvss_rating(score)
    fallback = build_cvss_vector_fallback(
        vuln.get('vuln_name', ''),
        vuln.get('description', ''),
        vuln.get('exploit_method', '')
    )

    cvss_vector = vuln.get('cvss_vector') or fallback['cvss_vector']
    cvss_reason = vuln.get('cvss_reason') or fallback['cvss_reason']

    return {
        'cvss_score': rating['score'],
        'risk_level_en': rating['level'],
        'risk_level_zh': rating['risk_name'],
        'cvss_vector': cvss_vector,
        'cvss_reason': cvss_reason
    }
