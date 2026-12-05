// English source keys and locale codes follow ALCOMD Desktop. Publisher text stays outside this catalog.
const messages = {
    'Color mode': { 'zh-CN': '颜色模式', 'ja-JP': 'カラーモード' },
    Language: { 'zh-CN': '界面语言(Language)', 'ja-JP': '言語設定(Language)' },
    System: { 'zh-CN': '跟随系统', 'ja-JP': 'システム設定' },
    Light: { 'zh-CN': '浅色', 'ja-JP': 'ライト' },
    Dark: { 'zh-CN': '深色', 'ja-JP': 'ダーク' },
    Close: { 'zh-CN': '关闭', 'ja-JP': '閉じる' },
    'Published by {publisher}': { 'zh-CN': '由 {publisher} 发布', 'ja-JP': '発行元：{publisher}' },
    'View on GitHub': { 'zh-CN': '在 GitHub 上查看', 'ja-JP': 'GitHub で見る' },
    'VPM package listing': { 'zh-CN': 'VPM 软件包目录', 'ja-JP': 'VPM パッケージ一覧' },
    'Search packages': { 'zh-CN': '搜索软件包', 'ja-JP': 'パッケージを検索' },
    Packages: { 'zh-CN': '软件包', 'ja-JP': 'パッケージ' },
    Name: { 'zh-CN': '名称', 'ja-JP': '名前' },
    Type: { 'zh-CN': '类型', 'ja-JP': '種類' },
    Avatars: { 'zh-CN': 'Avatar', 'ja-JP': 'アバター' },
    Worlds: { 'zh-CN': 'World', 'ja-JP': 'ワールド' },
    Any: { 'zh-CN': '通用', 'ja-JP': '共通' },
    Actions: { 'zh-CN': '操作', 'ja-JP': '操作' },
    'No matching packages.': { 'zh-CN': '没有匹配的软件包。', 'ja-JP': '一致するパッケージがありません。' },
    'Add to VCC': { 'zh-CN': '添加到 VCC', 'ja-JP': 'VCC に追加' },
    'Add repository to VCC': { 'zh-CN': '将存储库添加到 VCC', 'ja-JP': 'リポジトリを VCC に追加' },
    'Add to ALCOMD': { 'zh-CN': '添加到 ALCOMD', 'ja-JP': 'ALCOMD に追加' },
    'Package details': { 'zh-CN': '软件包详情', 'ja-JP': 'パッケージの詳細' },
    'Details for {name}': { 'zh-CN': '查看 {name} 的详情', 'ja-JP': '{name} の詳細' },
    'More actions for {name}': { 'zh-CN': '{name} 的更多操作', 'ja-JP': '{name} のその他の操作' },
    'Package information': { 'zh-CN': '软件包信息', 'ja-JP': 'パッケージ情報' },
    Author: { 'zh-CN': '作者', 'ja-JP': '作者' },
    'Author website': { 'zh-CN': '作者网站', 'ja-JP': '作者のウェブサイト' },
    Dependencies: { 'zh-CN': '依赖项', 'ja-JP': '依存関係' },
    Keywords: { 'zh-CN': '关键词', 'ja-JP': 'キーワード' },
    License: { 'zh-CN': '许可证', 'ja-JP': 'ライセンス' },
    'View license': { 'zh-CN': '查看许可证', 'ja-JP': 'ライセンスを表示' },
    'Repository URL': { 'zh-CN': '存储库地址', 'ja-JP': 'リポジトリの URL' },
    'How to add this repository': { 'zh-CN': '如何添加此存储库', 'ja-JP': 'リポジトリの追加方法' },
    'VCC instructions': {
        'en-US': 'Open Settings, select Packages, and choose Add Repository. Paste the URL below, review the repository, and confirm.',
        'zh-CN': '打开设置，进入软件包选项卡，选择添加存储库。粘贴下方地址，核对存储库信息后确认。',
        'ja-JP': '設定の「Packages」タブで「Add Repository」を選択します。下の URL を貼り付け、リポジトリの内容を確認して追加します。',
    },
    'ALCOMD instructions': {
        'en-US': 'Open your repository list and choose Add repository. Paste the URL below, review the repository, and confirm.',
        'zh-CN': '打开存储库列表并选择添加存储库。粘贴下方地址，核对存储库信息后确认。',
        'ja-JP': 'リポジトリ一覧を開き、「リポジトリを追加」を選択します。下の URL を貼り付け、内容を確認して追加します。',
    },
    'VCC documentation': { 'zh-CN': 'VCC 文档', 'ja-JP': 'VCC ドキュメント' },
    'Learn more': { 'zh-CN': '了解更多', 'ja-JP': '詳細を見る' },
    Copy: { 'zh-CN': '复制', 'ja-JP': 'コピー' },
    'Copy URL': { 'zh-CN': '复制地址', 'ja-JP': 'URL をコピー' },
    'URL copied.': { 'zh-CN': '已复制地址。', 'ja-JP': 'URL をコピーしました。' },
    'Copy the selected repository URL manually.': { 'zh-CN': '请手动复制已选中的存储库地址。', 'ja-JP': '選択したリポジトリの URL を手動でコピーしてください。' },
    'Download ZIP': { 'zh-CN': '下载 ZIP', 'ja-JP': 'ZIP をダウンロード' },
};

export function resolveLocale(selection, browserLocale = globalThis.navigator?.language ?? '') {
    if (selection === 'en-US' || selection === 'zh-CN' || selection === 'ja-JP') return selection;

    const language = browserLocale.replaceAll('_', '-').toLowerCase().split('-')[0];
    if (language === 'zh') return 'zh-CN';
    if (language === 'ja') return 'ja-JP';
    return 'en-US';
}

export function createTranslator(locale) {
    return (message, values) => {
        const pattern = messages[message]?.[locale] ?? message;
        return pattern.replace(/\{([a-zA-Z][a-zA-Z0-9]*)\}/g, (placeholder, name) => String(values?.[name] ?? placeholder));
    };
}
