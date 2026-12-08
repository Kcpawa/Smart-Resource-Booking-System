import { resourceApi } from "../api/resourceApi";
import usePagedList from "./usePagedList";

export default function useResources(params) {
  return usePagedList(resourceApi.list, params);
}
