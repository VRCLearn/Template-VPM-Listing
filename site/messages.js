// English source keys and locale codes follow ALCOMD Desktop. Publisher text stays outside this catalog.
const messages = {
    'Color mode': { 'zh-CN': '颜色模式', 'ja-JP': 'カラーモード' },
    Language: { 'zh-CN': '界面语言(Language)', 'ja-JP': '言語設定(Language)' },
    System: { 'zh-CN': '跟随系统', 'ja-JP': 'システム設定' },
    Light: { 'zh-CN': '浅色', 'ja-JP': 'ライト' },
    Dark: { 'zh-CN': '深色', 'ja-JP': 'ダーク' },
    Close: { 'zh-CN': '关闭', 'ja-JP': '閉じる' },
    'Published by {publisher}': { 'zh-CN': '由 {publisher} 发布', 'ja-JP': '発行元：{publisher}' },
    'VPM package listing': { 'zh-CN': 'VPM 软件包目录', 'ja-JP': 'VPM パッケージ一覧' },
    'Search packages...': { 'zh-CN': '搜索软件包…', 'ja-JP': 'パッケージを検索…' },
    Packages: { 'zh-CN': '软件包', 'ja-JP': 'パッケージ' },
    Name: { 'zh-CN': '名称', 'ja-JP': '名前' },
    Type: { 'zh-CN': '类型', 'ja-JP': '種類' },
    Avatar: { 'zh-CN': '虚拟形象', 'ja-JP': 'アバター' },
    World: { 'zh-CN': '世界', 'ja-JP': 'ワールド' },
    Any: { 'zh-CN': '通用', 'ja-JP': '共通' },
    Actions: { 'zh-CN': '操作', 'ja-JP': '操作' },
    'No matching packages.': { 'zh-CN': '没有匹配的软件包。', 'ja-JP': '一致するパッケージがありません。' },
    'Add to VCC/ALCOMD': { 'zh-CN': '添加到 VCC/ALCOMD', 'ja-JP': 'VCC/ALCOMD に追加' },
    'Package Info': { 'zh-CN': '软件包信息', 'ja-JP': 'パッケージ情報' },
    'Details for {name}': { 'zh-CN': '查看 {name} 的详情', 'ja-JP': '{name} の詳細' },
    'More actions for {name}': { 'zh-CN': '{name} 的更多操作', 'ja-JP': '{name} のその他の操作' },
    Author: { 'zh-CN': '作者', 'ja-JP': '作者' },
    'Author website': { 'zh-CN': '作者网站', 'ja-JP': '作者のウェブサイト' },
    Dependencies: { 'zh-CN': '依赖项', 'ja-JP': '依存関係' },
    Keywords: { 'zh-CN': '关键词', 'ja-JP': 'キーワード' },
    License: { 'zh-CN': '许可证', 'ja-JP': 'ライセンス' },
    'View license': { 'zh-CN': '查看许可证', 'ja-JP': 'ライセンスを表示' },
    'Listing URL': { 'zh-CN': '列表网址', 'ja-JP': '一覧の URL' },
    'VCC docs introduction': {
        'en-US': 'You can read more about Package Listings',
        'zh-CN': '有关软件包列表的更多信息，请参阅',
        'ja-JP': 'パッケージ一覧について詳しくは、こちらをご覧ください。',
    },
    'on the VCC docs': { 'zh-CN': 'VCC 文档', 'ja-JP': 'VCC ドキュメント' },
    Copy: { 'zh-CN': '复制', 'ja-JP': 'コピー' },
    'Copy URL': { 'zh-CN': '复制地址', 'ja-JP': 'URL をコピー' },
    'URL copied.': { 'zh-CN': '已复制地址。', 'ja-JP': 'URL をコピーしました。' },
    'Copy the selected repository URL manually.': { 'zh-CN': '请手动复制已选中的存储库地址。', 'ja-JP': '選択したリポジトリの URL を手動でコピーしてください。' },
    'Download .ZIP': { 'zh-CN': '下载 .ZIP', 'ja-JP': '.ZIP をダウンロード' },
    'Download .unitypackage': { 'zh-CN': '下载 .unitypackage', 'ja-JP': '.unitypackage をダウンロード' },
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
