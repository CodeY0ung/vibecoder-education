# PDF용 글꼴

`VibeOnPdfSans-*.ttf`는 PDF 내보내기(면접, 윤성혜 담당)에서 한글을 PDF에 넣을 때만 씁니다. 화면 글꼴이 아닙니다.

- 원본: Pretendard 1.3.9 (Kil Hyung-jin, SIL Open Font License 1.1, 전문은 `OFL.txt`)
- 바꾼 점: 가변 글꼴을 굵기 400·700으로 고정하고, 한글 음절·자모·영문·기호만 남기고, 레이아웃 기능과 힌팅을 뺐습니다.
- 원본 글꼴 이름(Reserved Font Name "Pretendard")은 바꾼 글꼴에 쓸 수 없어서 이름을 "VibeOn PDF Sans"로 바꿨습니다.
- 다시 만드는 방법: fontTools의 `varLib.instancer`(wght=400, 700) → `pyftsubset`(--layout-features='' --no-hinting) → name 표의 1·3·4·6번 이름 변경.
