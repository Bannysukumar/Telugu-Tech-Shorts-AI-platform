import { VideosPage } from "./VideosPage";

export function ProcessingPage() {
  return <VideosPage title="Processing" preset={{ generation_status: "processing" }} />;
}
