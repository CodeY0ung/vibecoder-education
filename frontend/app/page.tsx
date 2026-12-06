import { App } from "@/components/App";
import { Tour } from "@/components/tour/Tour";
import { ThemeSetting } from "@/components/theme/ThemeSetting";

export default function Page() {
  return (
    <>
      <ThemeSetting />
      <App />
      <Tour />
    </>
  );
}
