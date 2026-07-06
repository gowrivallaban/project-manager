import { Link, Outlet, useNavigate } from "react-router-dom";
import { Button, Dropdown, Layout, Space, Tag, Typography } from "antd";
import { DownOutlined, ProjectOutlined, TeamOutlined } from "@ant-design/icons";
import { useAuth } from "../auth/AuthContext";
import { useConfig } from "../config/ConfigContext";

const { Header, Content } = Layout;

export default function AppLayout() {
  const { user, isAdmin, logout } = useAuth();
  const config = useConfig();
  const navigate = useNavigate();

  const menuItems = [
    ...(isAdmin
      ? [{ key: "users", label: "Manage users", icon: <TeamOutlined /> }]
      : []),
    { key: "logout", label: "Sign out", danger: true },
  ];

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          background: "#001529",
          paddingInline: 24,
        }}
      >
        <Link to="/" style={{ color: "#fff", display: "flex", alignItems: "center", gap: 10 }}>
          <ProjectOutlined style={{ fontSize: 20 }} />
          <Typography.Text strong style={{ color: "#fff", fontSize: 16 }}>
            {config.app.name}
          </Typography.Text>
          {config.app.env === "dev" && <Tag color="gold">dev</Tag>}
        </Link>
        <Dropdown
          menu={{
            items: menuItems,
            onClick: ({ key }) => {
              if (key === "users") navigate("/admin/users");
              if (key === "logout") {
                logout();
                navigate("/login", { replace: true });
              }
            },
          }}
        >
          <Button type="text" style={{ color: "#fff" }}>
            <Space>
              {user?.full_name || user?.username}
              <Tag color={isAdmin ? "geekblue" : "default"} style={{ marginInline: 4 }}>
                {user?.role}
              </Tag>
              <DownOutlined />
            </Space>
          </Button>
        </Dropdown>
      </Header>
      <Content style={{ padding: 24 }}>
        <Outlet />
      </Content>
    </Layout>
  );
}
