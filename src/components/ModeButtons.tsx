export default function ModeButtons() {
  const choose = (mode: string) => {
    const shell = document.querySelector<HTMLElement>('.reader-shell');
    if (!shell) return;
    shell.dataset.mode = mode;
    localStorage.setItem('buffett-reader-mode', mode);
  };

  return (
    <div className="mode-group" role="group" aria-label="语言模式">
      <button className="mode-button" type="button" data-mode="zh" onClick={() => choose('zh')}>中文</button>
      <button className="mode-button" type="button" data-mode="en" onClick={() => choose('en')}>英文</button>
      <button className="mode-button" type="button" data-mode="side" onClick={() => choose('side')}>并排</button>
    </div>
  );
}
