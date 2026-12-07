"""Local, rule-based workflow planner for medical and academic tasks."""
import argparse
import json

MODULES = {
    'research': ('research', 'tadqiqot', 'pubmed', 'literature'),
    'medical': ('medical', 'clinical', 'tibbiy', 'klinik', 'diagnosis', 'davolash'),
    'academic': ('article', 'maqola', 'academic', 'manuscript', 'ilmiy'),
    'citation': ('citation', 'doi', 'reference', 'adabiyot', 'manba'),
    'statistics': ('statistics', 'statistika', 'regression', 'sample size'),
    'textbook': ('textbook', 'darslik', 'monografiya', 'qo‘llanma'),
    'editor': ('edit', 'tahrir', 'proofread'),
    'atlas': ('atlas', 'illustration', 'rasm', 'anatomy'),
    'document': ('document', 'docx', 'pdf', 'word'),
    'presentation': ('presentation', 'slide', 'slayd', 'taqdimot'),
    'developer': ('code', 'python', 'github', 'dastur', 'bot'),
    'automation': ('automation', 'avtomatlashtirish', 'workflow'),
    'project': ('project', 'loyiha', 'roadmap', 'reja'),
    'quality_control': ('audit', 'quality', 'tekshir', 'verifikatsiya'),
}


def plan(task: str) -> dict:
    """Return suggested modules and review steps; do not execute tasks."""
    if not isinstance(task, str) or len(task.encode('utf-8')) > 100_000:
        raise ValueError('Task must be text of at most 100000 UTF-8 bytes.')
    task = task.strip()
    if not task:
        raise ValueError('Task must not be empty.')
    normalized = task.casefold().replace("'", '‘').replace('’', '‘')
    selected = [name for name, terms in MODULES.items()
                if any(term in normalized for term in terms)]
    if not selected:
        selected = ['project']
    if 'quality_control' not in selected:
        selected.append('quality_control')
    checks = ['Verify inputs and document limitations.']
    if any(name in selected for name in ('medical', 'research', 'academic', 'citation', 'textbook')):
        checks.append('Verify claims and citations against primary sources; never invent evidence.')
    if 'medical' in selected:
        checks.append('Require qualified clinical review; not for patient-specific decisions.')
    if 'statistics' in selected:
        checks.append('Check study design, assumptions, missing data and reproducibility.')
    return {'task': task, 'mode': 'rule_based_planning', 'modules': ['master', *selected],
            'steps': ['Define deliverables and constraints.', 'Gather required inputs.',
                      'Perform work using selected modules or qualified reviewers.',
                      'Review outputs and report unresolved issues.'], 'checks': checks}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', help='Task description (Uzbek or English keywords)')
    args = parser.parse_args()
    try:
        print(json.dumps(plan(args.task), ensure_ascii=False, indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
