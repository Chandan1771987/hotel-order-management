class User < ApplicationRecord
  # Include default devise modules. Others available are:
  # :confirmable, :lockable, :timeoutable, :trackable and :omniauthable
  devise :database_authenticatable, :registerable,
         :recoverable, :rememberable, :validatable

  STAFF = 'staff'
  ADMIN = 'admin'
  ROLES = [STAFF, ADMIN].freeze

  validates :role, inclusion: { in: ROLES }

  scope :active_admins, -> { where(role: ADMIN, active: true) }

  def admin?
    role == ADMIN
  end

  def active_for_authentication?
    super && active?
  end
end
