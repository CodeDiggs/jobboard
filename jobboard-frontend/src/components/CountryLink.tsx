import type { ComponentProps } from "react";
import { browseHref } from "../data/locations";

type Props = ComponentProps<"a"> & { code: string; onChoose: (code: string) => void };

export default function CountryLink({ code, onChoose, ...props }: Props) {
  return <a {...props} href={browseHref(code)} onClick={event => {
    if (event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      onChoose(code);
    }
  }} />;
}
