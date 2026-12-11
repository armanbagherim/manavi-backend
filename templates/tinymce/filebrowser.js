function djangoFileBrowser(callback, value, meta) {
    var url = "{{ fb_url }}?pop=5&type=" + meta.filetype;

    tinyMCE.activeEditor.windowManager.openUrl(
        {
            'title': 'Django Filebrowser',
            'url': url,
            'width': window.innerWidth * 0.90,
            'height': window.innerHeight * 0.90,
            'onMessage': function (dialogApi, details) {
                callback(details.content)
                dialogApi.close()
            }
        },
    );
    return false
}
