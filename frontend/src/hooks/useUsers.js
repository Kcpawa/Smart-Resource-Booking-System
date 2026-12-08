import { userApi } from "../api/userApi";
import usePagedList from "./usePagedList";

export default function useUsers(params) {
  return usePagedList(userApi.list, params);
}
