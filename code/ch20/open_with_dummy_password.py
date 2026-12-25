# word: the hidden Word.Application instance; src: path of the sanitized copy
word.Documents.Open(
    src,
    ReadOnly=True,
    PasswordDocument="coworker-wrong-pwd",
    WritePasswordDocument="coworker-wrong-pwd",
    NoEncodingDialog=True
)
